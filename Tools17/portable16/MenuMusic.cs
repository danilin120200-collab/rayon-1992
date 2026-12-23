using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading;

// The launcher plays one PCM file with no external codec or media player.
// Keep a single stream alive through all menu pages. The gain is applied to
// our samples, so moving the slider never affects Windows or other apps.
sealed class MenuLoop {
    readonly byte[] data;
    readonly int start, end;
    int pos;
    double gain;
    internal readonly int Rate;
    internal int Position {get{return (pos-start)/4;}}
    internal int Frames {get{return (end-start)/4;}}
    const double MenuGain=.46;

    internal MenuLoop(byte[] bytes){
        data=bytes;
        if(bytes.Length<44 || BitConverter.ToUInt32(bytes,0)!=0x46464952 ||
           BitConverter.ToUInt32(bytes,8)!=0x45564157)throw new InvalidDataException("RIFF/WAVE");
        int limit=checked(8+(int)BitConverter.ToUInt32(bytes,4));
        if(limit>data.Length)throw new InvalidDataException("Truncated RIFF");
        for(int p=12;p<=limit-8;){
            uint id=BitConverter.ToUInt32(data,p);
            int size=checked((int)BitConverter.ToUInt32(data,p+4));
            p+=8;
            if(size>limit-p)throw new InvalidDataException("Truncated WAV chunk");
            if(id==0x20746d66){ // fmt
                if(size<16 || BitConverter.ToInt16(data,p)!=1 || BitConverter.ToInt16(data,p+2)!=2 ||
                   BitConverter.ToInt16(data,p+12)!=4 || BitConverter.ToInt16(data,p+14)!=16)
                    throw new InvalidDataException("Stereo PCM16 expected");
                Rate=BitConverter.ToInt32(data,p+4);
            }
            if(id==0x61746164){start=p;end=p+size;} // data
            p+=size+(size&1);
        }
        if(Rate<8000 || Rate>96000 || start<=0 || end<=start || (end-start)%4!=0)
            throw new InvalidDataException("Invalid PCM parameters");
        pos=start;
    }
    // A gain change ramps across a single 20 ms buffer. Frames that straddle
    // the end read directly from the first stereo sample, without a timer gap.
    internal void Fill(short[] output,int volume){
        double dest=MenuGain*Math.Min(100,Math.Max(0,volume))/100.0;
        double step=(dest-gain)/(output.Length/2);
        for(int i=0;i<output.Length;i+=2){
            gain+=step;
            output[i]=(short)(gain*(short)(data[pos]|data[pos+1]<<8));
            output[i+1]=(short)(gain*(short)(data[pos+2]|data[pos+3]<<8));
            pos+=4;
            if(pos==end)pos=start;
        }
        gain=dest;
    }
}

sealed class MenuMusic : IDisposable {
    const uint WaveMapper=0xffffffff, CallbackEvent=0x50000;
    const int Done=1;
    [StructLayout(LayoutKind.Sequential, Pack=2)]
    struct Format {
        internal ushort Tag,Channels;
        internal uint SamplesPerSec,BytesPerSec;
        internal ushort BlockAlign,Bits,Extra;
    }
    [StructLayout(LayoutKind.Sequential)]
    struct Header {
        internal IntPtr Data;
        internal int Length,Recorded;
        internal IntPtr User;
        internal int Flags,Loops;
        internal IntPtr Next,Reserved;
    }
    static readonly int HeaderSize=Marshal.SizeOf(typeof(Header));
    static readonly int FlagOffset=Marshal.OffsetOf(typeof(Header),"Flags").ToInt32();
    [DllImport("winmm.dll")] static extern int waveOutOpen(out IntPtr h,uint id,ref Format format,IntPtr callback,IntPtr user,uint flags);
    [DllImport("winmm.dll")] static extern int waveOutPrepareHeader(IntPtr h,IntPtr hdr,int size);
    [DllImport("winmm.dll")] static extern int waveOutWrite(IntPtr h,IntPtr hdr,int size);
    [DllImport("winmm.dll")] static extern int waveOutReset(IntPtr h);
    [DllImport("winmm.dll")] static extern int waveOutUnprepareHeader(IntPtr h,IntPtr hdr,int size);
    [DllImport("winmm.dll")] static extern int waveOutClose(IntPtr h);

    sealed class Block {
        internal IntPtr Address,Wave;
        internal bool Prepared,Queued;
        internal bool Pending {get{return Queued && (Marshal.ReadInt32(Address,FlagOffset)&Done)==0;}}
        internal void Prepare(IntPtr handle,int bytes){
            Wave=Marshal.AllocHGlobal(bytes);
            Address=Marshal.AllocHGlobal(HeaderSize);
            Marshal.StructureToPtr(new Header{Data=Wave,Length=bytes},Address,false);
            Check(waveOutPrepareHeader(handle,Address,HeaderSize));
            Prepared=true;
        }
        internal void Send(IntPtr handle,short[] data){
            Marshal.Copy(data,0,Wave,data.Length);
            Check(waveOutWrite(handle,Address,HeaderSize));
            Queued=true;
        }
        internal void Release(IntPtr handle){
            // Do not free a block if a failing driver still owns the samples.
            if(Prepared && waveOutUnprepareHeader(handle,Address,HeaderSize)!=0)return;
            if(Address!=IntPtr.Zero)Marshal.FreeHGlobal(Address);
            if(Wave!=IntPtr.Zero)Marshal.FreeHGlobal(Wave);
        }
    }

    readonly Thread worker;
    readonly Profile profile;
    readonly string file;
    volatile bool stopping;
    internal volatile int Buffers;
    internal volatile string Failure;
    internal MenuMusic(Profile settings,string path){
        profile=settings;
        file=path;
        worker=new Thread(Play){IsBackground=true,Name="Rayon menu audio"};
        worker.Start();
    }
    static void Check(int number){
        if(number!=0)throw new IOException("waveOut status "+number);
    }
    void Play(){
        try{
            if(new FileInfo(file).Length>128L*1024*1024)throw new InvalidDataException("Menu file size");
            var loop=new MenuLoop(File.ReadAllBytes(file));
            if(stopping)return;
            var format=new Format{Tag=1,Channels=2,SamplesPerSec=(uint)loop.Rate,
                BytesPerSec=(uint)loop.Rate*4,BlockAlign=4,Bits=16,Extra=0};
            using(var signal=new AutoResetEvent(false)){
                var blocks=new[]{new Block(),new Block(),new Block()};
                var samples=new short[loop.Rate/50*2];
                IntPtr device;
                Check(waveOutOpen(out device,WaveMapper,ref format,
                    signal.SafeWaitHandle.DangerousGetHandle(),IntPtr.Zero,CallbackEvent));
                try{
                    foreach(var block in blocks)block.Prepare(device,samples.Length*2);
                    int next=0;
                    while(true){
                        var block=blocks[next];
                        if(block.Pending){
                            if(!signal.WaitOne(120) && stopping)break;
                            continue;
                        }
                        bool last=stopping;
                        if(last && Buffers==0)break;
                        loop.Fill(samples,last?0:profile.Volume);
                        block.Send(device,samples);
                        Buffers++;
                        if(last){
                            for(int i=0;i<7 && block.Pending;i++)signal.WaitOne(22);
                            break;
                        }
                        next=(next+1)%blocks.Length;
                    }
                }finally{
                    waveOutReset(device);
                    foreach(var block in blocks)block.Release(device);
                    waveOutClose(device);
                }
            }
        }catch(Exception e){
            // Audio can be absent, for example when all output devices are
            // unplugged. A sound driver error should not prevent starting UE.
            Failure=e.Message;
        }
    }
    public void Dispose(){
        stopping=true;
        worker.Join(1500);
    }
}

using System;
using System.IO;
using System.Reflection;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Windows.Forms;
using System.Threading;
[assembly: AssemblyTitle("Район-1992")]
[assembly: AssemblyProduct("Район-1992 • После дождя")]
[assembly: AssemblyDescription("Игровая сборка для тестирования")]
[assembly: AssemblyVersion("0.16.0.0")]
[assembly: AssemblyFileVersion("0.16.0.0")]

static class Launch {
    const string Title="Район-1992";
    static int Notice(string text,bool quiet) {
        if(!quiet) MessageBox.Show(text,Title,MessageBoxButtons.OK,MessageBoxIcon.Information);
        return 1;
    }
    [STAThread]
    static int Main(string[] args) {
        bool capture=args.Length==1 && args[0]=="--menu-proof";
        bool test=capture || (args.Length==1 && args[0]=="--check");
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        bool first;
        try {
            using (var guard=new Mutex(true,@"Local\Rayon1992_Playtest_016"+(test?"_Check":""),out first)) {
                if(!first)return Notice("Игра уже запущена. Переключитесь на неё через Alt + Tab.",test);
                try {return Play(test,capture);}
                finally {guard.ReleaseMutex();}
            }
        } catch(Exception ex) {
            return Notice("Не удалось открыть игру.\n\n"+ex.Message+"\n\nРаспакуйте архив целиком в обычную папку, например в «Документы».",test);
        }
    }
    static int Play(bool test,bool capture){
        var dir=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"Game");
        var bin=Path.Combine(dir,"Engine","Binaries","Win64");
        var exe=Path.Combine(bin,"UnrealGame.exe");
        var pak=Path.Combine(dir,"Rayon1992","Content","Paks","Rayon1992-Windows.pak");
        if(!File.Exists(exe)||!File.Exists(pak)||!File.Exists(Path.Combine(bin,"msvcp140.dll"))||
            new FileInfo(pak).Length!=__PAK_SIZE__L || new FileInfo(exe).Length!=__EXE_SIZE__L)
            return Notice("Рядом с Rayon1992.exe нужна полная папка Game.\n\nНажмите «Извлечь все» у ZIP-архива и откройте игру из распакованной папки.",test);
        if(capture){
            var settings=new Profile(Path.Combine(dir,"Rayon1992","Saved"));
            using(var menu=new Lobby(settings,false))
                menu.Proof(Path.Combine(dir,"QA","Menu"));
            return 0;
        }
        bool window=!test && (Control.ModifierKeys & Keys.Shift)!=0;
        var bounds=Screen.PrimaryScreen.Bounds;
        string mode=window?"-windowed -ResX=1280 -ResY=720":
          "-fullscreen -windowedfullscreen -ResX="+bounds.Width+" -ResY="+bounds.Height;
        var start=new ProcessStartInfo(exe,"\"../../../Rayon1992/Rayon1992.uproject\" -dx11 -nosplash -NoSteam -NoScreenMessages "+mode);
        start.UseShellExecute=false;
        start.WorkingDirectory=bin;
        if(test){
            string qa=Path.Combine(dir,"QA");
            Directory.CreateDirectory(qa);
            start.WindowStyle=ProcessWindowStyle.Hidden;
            start.Arguments+=" -RenderOffscreen -RayonMenu -unattended -NoSound -NoScreenMessages -NoCrashDialog -NoCrashReportClient -benchmark -fps=30 -seconds=31 -NoLogTimes -ForceLogFlush \"-UserDir="+qa+"\" \"-abslog="+Path.Combine(qa,"Check.log")+"\"";
            using(var smoke=Process.Start(start)){
                if(smoke==null)return 1;
                smoke.WaitForExit();
                return smoke.ExitCode;
            }
        }
        string userDir=Path.Combine(dir,"Rayon1992");
        var profile=new Profile(Path.Combine(userDir,"Saved"));
        using(var lobby=new Lobby(profile,window)){
            using(var theme=new MenuMusic(profile,Path.Combine(dir,"Music","Menu.wav"))){
                lobby.Show();
                while(!lobby.IsDisposed && lobby.Visible && !lobby.Loading &&
                        lobby.DialogResult==DialogResult.None){
                    Application.DoEvents();
                    Thread.Sleep(10);
                }
                profile.Save();
                if(lobby.IsDisposed || !lobby.Loading)return 0;
            }
            // Keep the original menu HWND and playable desktop mode throughout map startup.
            var logs=Path.Combine(userDir,"Saved","Logs");
            Directory.CreateDirectory(logs);
            var log=Path.Combine(logs,"Rayon1992.log");
            DateTime boot=DateTime.UtcNow;
            start.Arguments+=" \"-UserDir="+userDir+"\" \"-abslog="+log+"\""+profile.Arguments(lobby.Resume);
            lobby.TopMost=true;
            lobby.Refresh();
            using(var game=Process.Start(start)){
                if(game==null)return Notice("Windows не удалось запустить игру.",false);
                var elapsed=Stopwatch.StartNew();
                long ready=-1,next=0;
                bool own=true;
                while(!game.WaitForExit(34) && !lobby.IsDisposed){
                    Application.DoEvents();
                    if(lobby.IsDisposed)break;
                    long ms=elapsed.ElapsedMilliseconds;
                    if(ms>=next){
                        next=ms+160;
                        uint process;
                        var front=GetForegroundWindow();
                        GetWindowThreadProcessId(front,out process);
                        own=front==lobby.Handle || process==(uint)game.Id;
                        if(lobby.TopMost!=own)lobby.TopMost=own;
                        if(ready<0 && Displayed(log,boot))ready=ms;
                        // Release to the game if its log is unavailable. Never obscure an error dialog.
                        if(ready<0 && ms>120000)break;
                    }
                    if(ready>=0){
                        double fade=(ms-ready-150)/270.0;
                        if(fade>=1)break;
                        if(fade>0)lobby.Opacity=1-fade;
                    }
                    lobby.Invalidate();
                }
                if(!lobby.IsDisposed){
                    lobby.TopMost=false;
                    lobby.Hide();
                }
                if(!game.HasExited && own){
                    game.Refresh();
                    if(game.MainWindowHandle!=IntPtr.Zero)SetForegroundWindow(game.MainWindowHandle);
                }
                game.WaitForExit();
                if(game.ExitCode!=0)
                    Notice("Игра завершилась с кодом 0x"+unchecked((uint)game.ExitCode).ToString("X8")+
                    ".\n\nПроверьте, что архив извлечён полностью. Для запуска в окне удерживайте Shift при открытии игры.\n\nЖурнал находится в Game\\Rayon1992\\Saved\\Logs.",false);
                return game.ExitCode;
            }
        }
    }
    [System.Runtime.InteropServices.DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [System.Runtime.InteropServices.DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr handle,out uint id);
    [System.Runtime.InteropServices.DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr handle);
    static bool Displayed(string log,DateTime boot){
        try {
            if(!File.Exists(log)||File.GetLastWriteTimeUtc(log)<boot)return false;
            using(var f=new FileStream(log,FileMode.Open,FileAccess.Read,FileShare.ReadWrite|FileShare.Delete)){
                if(f.Length>262144)f.Seek(-262144,SeekOrigin.End);
                using(var rd=new StreamReader(f)){
                    var s=rd.ReadToEnd();
                    return s.Contains("World15.Visible");
                }
            }
        } catch(IOException){} catch(UnauthorizedAccessException){}
        return false;
    }
}

using System;
using System.IO;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Reflection;
using System.Text;
using System.Windows.Forms;

// Read-only summary of this build's tagged UE 5.9 SaveGame format. Unreal owns
// the slots and validates the data again on load. The launcher never writes them.
sealed class SlotSummary {
    readonly byte[] data;
    readonly string tags;
    const string GameClass="/Game/Logic/BP_YardOptions.BP_YardOptions_C\0";
    const string IntTag="\0\u000c\0\0\0IntProperty\0\0\0\0\0\u0004\0\0\0\0";
    internal readonly DateTime ModifiedUtc;
    SlotSummary(byte[] bytes,DateTime modified){
        data=bytes;
        tags=Encoding.ASCII.GetString(data);
        ModifiedUtc=modified;
    }
    internal static SlotSummary Read(string path){
        try {
            var file=new FileInfo(path);
            if(file.Exists && file.Length>64 && file.Length<1048576){
                var result=new SlotSummary(File.ReadAllBytes(path),file.LastWriteTimeUtc);
                if(result.tags.StartsWith("GVAS",StringComparison.Ordinal)
                    && result.tags.IndexOf(GameClass,StringComparison.Ordinal)>=0
                    && result.tags.EndsWith("None\0\0\0\0\0",StringComparison.Ordinal))
                    return result;
            }
        }catch(IOException){}catch(UnauthorizedAccessException){}
        return null;
    }
    internal int Value(string name){
        string token="\0"+name+IntTag;
        int at=tags.IndexOf(token,StringComparison.Ordinal);
        if(at<3 || at+token.Length+4>data.Length || BitConverter.ToInt32(data,at-3)!=name.Length+1)return 0;
        return BitConverter.ToInt32(data,at+token.Length);
    }
    internal int Progress {
        get {
            int total=Value("StoryTotal"),done=Value("StoryDone");
            return total<=0?0:(int)(100L*Math.Max(0,Math.Min(total,done))/total);
        }
    }
}

// Only allowlisted key names and numeric choices can reach the game command line.
// WASD are shared with the character Blueprint. Alt, Esc, Tab and function keys
// remain available for the OS, pause, help and the in-game quality menu.
sealed class Profile {
    internal const string Defaults="ECJVRFGHMZ";
    internal const string Letters="BCEFGHIJKLMNPQRTUVXZ";
    internal static readonly string[] Actions={
        "Действие","Присесть / встать","Куртка","Камера","Вернуть машину",
        "Джеб / выйти на ринг","Удар дальней рукой / гудок","Интерфейс","Карта и пауза","Мотор (удерживать 1,5 с)"
    };
    internal int Quality=2;
    internal volatile int Volume=100;
    internal char[] Bindings=Defaults.ToCharArray();
    internal readonly string Saved;
    string ProfilePath { get {return Path.Combine(Saved,"Options.ini");} }
    internal string SlotFile(int i) {return Path.Combine(Saved,"SaveGames","RayonSlot"+i+".sav");}
    internal bool AnySlot {
        get { for(int i=0;i<6;i++)if(File.Exists(SlotFile(i)))return true; return false; }
    }
    internal SlotSummary Latest(out int index){
        index=-1;
        SlotSummary best=null;
        for(int i=0;i<6;i++){
            SlotSummary slot=SlotSummary.Read(SlotFile(i));
            if(slot==null || slot.Value("StoryVersion")!=140)continue;
            if(best==null || slot.ModifiedUtc>best.ModifiedUtc){best=slot;index=i;}
        }
        return best;
    }
    internal SlotSummary Story { get {int id;return Latest(out id);} }
    internal bool HasSlot { get {return Story!=null;} }

    internal Profile(string saved){
        Saved=saved;
        if(File.Exists(ProfilePath)){
            foreach(string raw in File.ReadAllLines(ProfilePath)){
                string[] s=raw.Trim().Split('=');
                if(s.Length!=2)continue;
                int n;
                if(s[0]=="quality" && int.TryParse(s[1],out n) && n>=1 && n<=3)Quality=n;
                if(s[0]=="volume" && int.TryParse(s[1],out n) && n>=0 && n<=100 && n%5==0)Volume=n;
                if(s[0]=="bindings"){
                    string candidate=s[1];
                    // Preserve old assignments, including an action already on Z.
                    // Give ignition the free former action key where possible.
                    if(candidate.Length==9){
                        foreach(char key in "Z"+Defaults+Letters)
                            if(candidate.IndexOf(key)<0){candidate+=key;break;}
                    }
                    if(candidate.Length==Defaults.Length){
                        // Preserve unaffected assignments when O/Y become fixed vehicle keys.
                        char[] adjusted=candidate.ToCharArray();
                        for(int i=0;i<adjusted.Length;i++)
                            if(adjusted[i]=='O'||adjusted[i]=='Y')
                                foreach(char key in Defaults[i]+Letters)
                                    if(Array.IndexOf(adjusted,key)<0){adjusted[i]=key;break;}
                        candidate=new string(adjusted);
                    }
                    if(Valid(candidate))Bindings=candidate.ToCharArray();
                }
            }
        }
        // Reflect F1/F2/F4 and pause-menu changes, even with no log file.
        var video=SlotSummary.Read(Path.Combine(Saved,"SaveGames","RayonGraphics.sav"));
        if(video!=null && video.ModifiedUtc>File.GetLastWriteTimeUtc(ProfilePath)){
            int preset=video.Value("Preset");
            if(preset>=1 && preset<=3)Quality=preset;
        }
    }
    static bool Valid(string s){
        if(s.Length!=Defaults.Length)return false;
        for(int i=0;i<s.Length;i++)if(Letters.IndexOf(s[i])<0 || s.IndexOf(s[i])!=i)return false;
        return true;
    }
    internal bool Assign(int row,char value){
        if(Letters.IndexOf(value)<0 || row<0 || row>=Bindings.Length)return false;
        int other=Array.IndexOf(Bindings,value);
        if(other>=0)Bindings[other]=Bindings[row];
        Bindings[row]=value;
        return true;
    }
    internal void Save(){
        Directory.CreateDirectory(Saved);
        string temporary=ProfilePath+".new";
        File.WriteAllLines(temporary,new[]{"[Rayon1992]","quality="+Quality,
                "volume="+Volume,"bindings="+new string(Bindings)},new UTF8Encoding(false));
        if(File.Exists(ProfilePath)){
            // On non-NTFS USB drives File.Replace may be unavailable.
            try {File.Replace(temporary,ProfilePath,null);}
            catch(IOException){File.Copy(temporary,ProfilePath,true); File.Delete(temporary);}
        }else File.Move(temporary,ProfilePath);
    }
    internal string Arguments(bool resume){
        var result=new StringBuilder(resume?" -RayonContinue":" -RayonNew");
        if(resume){
            int index;
            if(Latest(out index)==null)throw new IOException("Сохранение недоступно");
            result.Append(" -RayonSlot").Append(index);
        }
        result.Append(" -RayonPreset").Append(Quality).Append(" -RayonGain").Append(Volume/5);
        for(int i=0;i<Defaults.Length;i++)
            if(Bindings[i]!=Defaults[i])result.Append(" -RayonKey").Append(Defaults[i]).Append('_').Append(Bindings[i]);
        return result.ToString();
    }
}

sealed class Lobby : Form {
    internal enum Page {Home, Options, Controls, Confirm}
    internal Page ScreenPage {get; private set;}
    internal int Row {get; private set;}
    internal bool Resume {get; private set;}
    internal bool Capturing {get; private set;}
    readonly Profile profile;
    readonly Stream photo = Assembly.GetExecutingAssembly().GetManifestResourceStream("courtyard");
    readonly Image yard;
    readonly bool hasSlot,existingSlot;
    readonly string saveCaption,progress;
    string message="";
    bool drag;
    int lastVolume=100;
    const int WidthDesign=1280, HeightDesign=720;
    static readonly Color Ink=Color.FromArgb(11,19,21), Cream=Color.FromArgb(251,241,216),
        Gold=Color.FromArgb(244,184,106), Ash=Color.FromArgb(195,202,192), Gray=Color.FromArgb(148,157,150);
    static readonly string[] HomeItems={"Новая игра","Продолжить игру","Настройки игры","Выход"};
    static readonly string[] Levels={"Минимальное","Среднее","Максимальное"};

    internal Lobby(Profile settings,bool windowed){
        profile=settings;
        var story=profile.Story;
        hasSlot=story!=null;
        existingSlot=profile.AnySlot;
        progress=(hasSlot?story.Progress:0)+" %";
        saveCaption=hasSlot ? "Сохранено   " + story.ModifiedUtc.ToLocalTime().ToString("dd.MM.yyyy   HH:mm")
                     : existingSlot?"Не удалось прочитать сохранение":"Сохранений пока нет";
        Row=hasSlot?1:0;
        yard=Image.FromStream(photo);
        DoubleBuffered=true;
        Text="Район-1992  •  После дождя";
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        AutoScaleMode=AutoScaleMode.None;
        BackColor=Ink;
        StartPosition=FormStartPosition.Manual;
        Rectangle r=windowed?Screen.PrimaryScreen.WorkingArea:Screen.PrimaryScreen.Bounds;
        if(windowed){
            FormBorderStyle=FormBorderStyle.FixedSingle;
            MaximizeBox=false;
            Size=new Size(Math.Min(1280,r.Width),Math.Min(720,r.Height));
            Location=new Point(r.Left+(r.Width-Width)/2,r.Top+(r.Height-Height)/2);
        }else{
            FormBorderStyle=FormBorderStyle.None;
            Bounds=r;
        }
    }
    protected override void Dispose(bool disposing){
        if(disposing){yard.Dispose();photo.Dispose();}
        base.Dispose(disposing);
    }
    static int Count(Page page){
        switch(page){
            case Page.Controls: return Profile.Defaults.Length+2;
            case Page.Confirm: return 2;
            default: return 4;
        }
    }
    static Rectangle Area(Page page,int at){
        switch(page){
            case Page.Home: return new Rectangle(84,304+at*65,356,58);
            case Page.Confirm: return new Rectangle(84,340+at*65,394,58);
            case Page.Options: return new Rectangle(84,197+at*96,at==3?290:684,74);
            default:
                if(at<Profile.Defaults.Length)return new Rectangle(84+(at/5)*405,175+(at%5)*72,390,60);
                if(at==Profile.Defaults.Length)return new Rectangle(489,552,390,58);
                return new Rectangle(84,552,256,58);
        }
    }
    static Rectangle VolumeBar { get { return new Rectangle(366,215,298,38); } }
    static Rectangle PresetAt(int idx){return new Rectangle(260+idx*166,305,166,50);}
    int RowAt(Point p){
        for(int i=0;i<Count(ScreenPage);i++)if(Area(ScreenPage,i).Contains(p))return i;
        return -1;
    }
    void ShowPage(Page page,int at){
        ScreenPage=page;
        Row=at;
        message="";
        Capturing=false;
        drag=false;
        Cursor=Cursors.Default;
        Invalidate();
    }
    bool EnabledAt(int at){return ScreenPage!=Page.Home || at!=1 || hasSlot;}
    void Wave(int by){
        int n=Count(ScreenPage);
        do{Row=(Row+by+n)%n;}while(!EnabledAt(Row));
        message="";
    }
    void Back(){
        if(Capturing){Capturing=false; message="";return;}
        switch(ScreenPage){
            case Page.Home: DialogResult=DialogResult.Cancel;break;
            case Page.Confirm: ShowPage(Page.Home,0);break;
            case Page.Controls: ShowPage(Page.Options,2);break;
            case Page.Options: ShowPage(Page.Home,2);break;
        }
    }
    internal bool Loading {get; private set;}
    readonly System.Diagnostics.Stopwatch spin=new System.Diagnostics.Stopwatch();
    internal void PresentLoading(){
        Loading=true;
        ScreenPage=Page.Home;
        drag=false;
        Capture=false;
        Cursor=Cursors.Default;
        spin.Restart();
        Refresh();
    }
    void Start(bool resume){
        if(Loading)return;
        if(resume&&!profile.HasSlot){message="Сохранение недоступно";return;}
        Resume=resume;
        PresentLoading();
    }
    void Adjust(int direction){
        if(Row==0)profile.Volume=Math.Max(0,Math.Min(100,profile.Volume+direction*5));
        if(Row==1)profile.Quality=1+(profile.Quality+direction+2)%3;
    }
    void ToggleSound(){
        if(profile.Volume>0){
            lastVolume=profile.Volume;
            profile.Volume=0;
        }else profile.Volume=lastVolume;
    }
    void SelectItem(){
        if(!EnabledAt(Row))return;
        switch(ScreenPage){
            case Page.Home:
                if(Row==0 && existingSlot)ShowPage(Page.Confirm,0);
                else if(Row<2)Start(Row==1);
                else if(Row==2)ShowPage(Page.Options,0);
                else Back();
                break;
            case Page.Options:
                if(Row==0)ToggleSound();
                else if(Row==1)Adjust(1);
                else if(Row==2)ShowPage(Page.Controls,0);
                else Back();
                break;
            case Page.Controls:
                if(Row<Profile.Defaults.Length)Capturing=true;
                else if(Row==Profile.Defaults.Length){profile.Bindings=Profile.Defaults.ToCharArray();message="Стандартные клавиши восстановлены";}
                else Back();
                break;
            case Page.Confirm:
                if(Row==0)Back(); else Start(false);
                break;
        }
    }
    internal void Press(Keys key){
        if(key==Keys.Escape)Back();
        else if(Capturing){
            if(key<Keys.A || key>Keys.Z || !profile.Assign(Row,(char)key))
                message="Заняты W, A, S, D, O и Y";
            else{Capturing=false;message="";}
        }else if(key==Keys.Tab || key==Keys.Down)Wave(1);
        else if(key==Keys.Up)Wave(-1);
        else if(key==Keys.Enter || key==Keys.Space)SelectItem();
        else if(key==Keys.Left || key==Keys.Right){
            int dir=key==Keys.Left?-1:1;
            if(ScreenPage==Page.Options && Row<2)Adjust(dir);
            else if(ScreenPage==Page.Controls){
                if(Row<Profile.Defaults.Length)Row=(Row+5)%Profile.Defaults.Length;
                else Row=Row==Profile.Defaults.Length?Profile.Defaults.Length+1:Profile.Defaults.Length;
                message="";
            }
            else Wave(dir);
        }
        Invalidate();
    }
    protected override bool ProcessCmdKey(ref Message msg, Keys keyData){
        if(Loading)return true;
        if((keyData&(Keys.Alt|Keys.Control))!=0)return base.ProcessCmdKey(ref msg,keyData);
        // Holding Enter must not confirm an irreversible choice on the next page.
        Keys key=keyData&Keys.KeyCode;
        if((msg.LParam.ToInt64()&0x40000000L)==0 || key==Keys.Left || key==Keys.Right || key==Keys.Down || key==Keys.Up)
            Press(key);
        return true;
    }
    static float ScaleFor(Size size){return Math.Min(size.Width/(float)WidthDesign,size.Height/(float)HeightDesign);}
    Point FromWindow(Point p){
        float s=ScaleFor(ClientSize);
        return new Point((int)(p.X/s-LeftMargin(ClientSize,s)),(int)(p.Y/s-TopMargin(ClientSize,s)));
    }
    static float LeftMargin(Size size,float s){return Math.Max(0f,(size.Width/s-WidthDesign)*.12f);}
    static float TopMargin(Size size,float s){return Math.Max(0f,(size.Height/s-HeightDesign)*.5f);}
    void DragVolume(int x){
        profile.Volume=5*Math.Max(0,Math.Min(20,(int)Math.Round((x-VolumeBar.Left)*20d/VolumeBar.Width)));
        Invalidate();
    }
    internal void ClickAt(Point p){
        if(Capturing){Capturing=false;message="";Invalidate();return;}
        int item=RowAt(p);
        if(item<0 || !EnabledAt(item))return;
        Row=item;
        message="";
        if(ScreenPage==Page.Options && Row==0){
            if(p.X>=VolumeBar.Left-8 && p.X<=VolumeBar.Right+8){
                drag=true;
                DragVolume(p.X);
            }else ToggleSound();
        }else if(ScreenPage==Page.Options && Row==1){
            if(p.X<PresetAt(0).Left)Adjust(1);
            else profile.Quality=Math.Min(3,1+(p.X-PresetAt(0).Left)/PresetAt(0).Width);
        }else SelectItem();
        Invalidate();
    }
    protected override void OnMouseDown(MouseEventArgs e){
        if(Loading)return;
        if(e.Button==MouseButtons.Right){Back();Invalidate();}
        else if(e.Button==MouseButtons.Left)ClickAt(FromWindow(e.Location));
        base.OnMouseDown(e);
    }
    protected override void OnMouseUp(MouseEventArgs e){drag=false;base.OnMouseUp(e);}
    protected override void OnMouseCaptureChanged(EventArgs e){if(!Capture)drag=false;base.OnMouseCaptureChanged(e);}
    protected override void OnMouseMove(MouseEventArgs e){
        if(Loading)return;
        base.OnMouseMove(e);
        Point p=FromWindow(e.Location);
        if(drag && e.Button==MouseButtons.Left){DragVolume(p.X);return;}
        if(Capturing)return;
        int item=RowAt(p);
        Cursor=item>=0&&EnabledAt(item)?Cursors.Hand:Cursors.Default;
        if(item>=0 && EnabledAt(item) && item!=Row){
            Row=item;
            message="";
            Invalidate();
        }
    }
    protected override void OnMouseWheel(MouseEventArgs e){
        if(Loading)return;
        if(Capturing)return;
        if(ScreenPage==Page.Options && Row<2)Adjust(Math.Sign(e.Delta));else Wave(-Math.Sign(e.Delta));
        Invalidate();
    }

    static void Fill(Graphics g,Color c,float x,float y,float w,float h){
        using(var brush=new SolidBrush(c))g.FillRectangle(brush,x,y,w,h);
    }
    static void Write(Graphics g,string value,float x,float y,float size,Color color,FontStyle style=FontStyle.Regular,string family="Segoe UI",StringAlignment alignment=StringAlignment.Near){
        using(var font=new Font(family,size,style,GraphicsUnit.Pixel))
        using(var pen=new SolidBrush(color))
        using(var fmt=(StringFormat)StringFormat.GenericTypographic.Clone()){
            fmt.Alignment=alignment;
            fmt.LineAlignment=StringAlignment.Center;
            fmt.FormatFlags|=StringFormatFlags.NoWrap;
            g.DrawString(value,font,pen,x,y,fmt);
        }
    }
    static void Fade(Graphics g,float x,float y,float width,float height,bool vertical,Color from,Color to){
        var box=new RectangleF(x,y,width,height);
        using(var brush=new LinearGradientBrush(box,from,to,vertical?90:0))g.FillRectangle(brush,box);
    }
    void Scenery(Graphics g,Size viewport){
        int w=viewport.Width,h=viewport.Height;
        float ds=ScaleFor(viewport);
        int start=(int)((LeftMargin(viewport,ds)+168)*ds);
        float s=Math.Max((w-start)/(float)yard.Width,h/(float)yard.Height);
        int px=(int)Math.Ceiling(yard.Width*s),py=(int)Math.Ceiling(yard.Height*s);
        g.Clear(Ink);
        g.DrawImage(yard,start,(h-py)/2,px,py);
        bool soft=ScreenPage==Page.Home;
        int range=(int)((soft?569:951)*ds);
        Fade(g,start-1,0,range,h,false,Ink,Color.FromArgb(soft?0:62,Ink));
        if(!soft)Fill(g,Color.FromArgb(62,Ink),start-1+range,0,w,h);
        Fade(g,0,h*.72f,w,h*.28f,true,Color.FromArgb(0,Ink),Color.FromArgb(208,Ink));
    }
    void Stripe(Graphics g,Rectangle r,bool active,bool dark){
        if(dark)Fill(g,Color.FromArgb(122,Ink),r.Left,r.Top,r.Width,r.Height);
        if(!active)return;
        Fade(g,r.Left,r.Top,r.Width,r.Height,false,Color.FromArgb(48,Gold),Color.FromArgb(10,Gold));
        Fill(g,Gold,r.Left,r.Top,4,r.Height);
    }
    void PaintHome(Graphics g){
        Write(g,"РАЙОН",80,145,78,Cream,FontStyle.Bold,"Arial");
        Write(g,"1992",376,145,78,Gold,FontStyle.Bold,"Arial");
        Write(g,"После дождя",88,215,34,Cream,FontStyle.Italic,"Georgia");
        for(int i=0;i<4;i++){
            Rectangle r=Area(Page.Home,i);
            bool active=Row==i;
            Stripe(g,r,active,false);
            Color tint=active?Gold:EnabledAt(i)?Cream:Gray;
            Write(g,HomeItems[i],r.Left+22,r.Top+28,25,tint,active?FontStyle.Bold:FontStyle.Regular);
            if(i==1)Write(g,progress,r.Right-18,r.Top+29,20,tint,FontStyle.Regular,"Segoe UI",StringAlignment.Far);
        }
        Write(g,message!=""?message:saveCaption,87,599,17,Ash);
    }
    void PaintOptions(Graphics g){
        Write(g,"Настройки игры",84,122,43,Cream,FontStyle.Bold);
        for(int i=0;i<4;i++){
            Rectangle r=Area(Page.Options,i);
            Stripe(g,r,i==Row,i!=3);
            Color color=i==Row?Gold:Cream;
            string[] headings={"Громкость звука","Графика","Управление","Назад"};
            Write(g,headings[i],r.Left+22,r.Top+36,23,color,FontStyle.Bold);
            switch(i){
                case 0:
                    var bar=VolumeBar;
                    for(int j=0;j<20;j++){
                        int x=bar.Left+j*15;
                        Fill(g,j<profile.Volume/5?Gold:Color.FromArgb(78,87,82),x,bar.Top+6,10,26);
                    }
                    Write(g,profile.Volume+" %",r.Right-23,r.Top+36,19,Cream,FontStyle.Bold,"Segoe UI",StringAlignment.Far);
                    break;
                case 1:
                    for(int j=0;j<3;j++){
                        var option=PresetAt(j);
                        bool selected=profile.Quality==j+1;
                        if(selected)Fill(g,Gold,option.Left+4,option.Top+1,option.Width-8,option.Height-2);
                        Write(g,Levels[j],option.Left+option.Width/2,option.Top+24,18,
                              selected?Ink:Ash,selected?FontStyle.Bold:FontStyle.Regular,"Segoe UI",StringAlignment.Center);
                    }
                    break;
                case 2:
                    Write(g,"Назначить клавиши    ›",r.Right-22,r.Top+36,19,Ash,FontStyle.Regular,"Segoe UI",StringAlignment.Far);
                    break;
            }
        }
        Write(g,Row==0?(profile.Volume==0?"Enter     Вернуть звук":"Enter     Выключить звук"):
                 Row==1?"F1 — 78 %      F2 — 100 %      F4 — 100 %      F3 — счётчик кадров":
                 "Изменения сохраняются при выходе из меню.",86,599,17,Ash);
    }
    void PaintKeys(Graphics g){
        Write(g,"Управление",84,115,43,Cream,FontStyle.Bold);
        for(int i=0;i<Count(Page.Controls);i++){
            Rectangle r=Area(Page.Controls,i);
            bool active=i==Row;
            Stripe(g,r,active,i<Profile.Defaults.Length);
            Write(g,i<Profile.Defaults.Length?Profile.Actions[i]:i==Profile.Defaults.Length?"Вернуть стандартные клавиши":"Назад",
                r.Left+20,r.Top+29,i==Profile.Defaults.Length?19:21,active?Gold:Cream,active?FontStyle.Bold:FontStyle.Regular);
            if(i<Profile.Defaults.Length){
                Fill(g,active?Gold:Color.FromArgb(56,Ash),r.Right-62,r.Top+11,44,38);
                Write(g,Capturing&&active?"…":profile.Bindings[i].ToString(),r.Right-40,r.Top+30,22,
                      active?Ink:Cream,FontStyle.Bold,"Arial",StringAlignment.Center);
            }
        }
        string help=Capturing?"Нажмите букву. Занятые клавиши поменяются местами.":"WASD — движение. Пробел — прыжок или ручник. O — фары. [ ] — поворотники. Y — заправка.";
        if(Capturing||message!=""){
            Write(g,message!=""?message:help,86,643,17,Capturing?Gold:Ash);
        }else{
            Write(g,help,86,626,16,Ash);
            Write(g,"Ctrl — медленно. Правый Shift — быстрый шаг. Ctrl + левый Shift — бег трусцой. Левый Shift — спринт.",86,651,16,Ash);
        }
    }
    void PaintConfirm(Graphics g){
        Write(g,"Начать новую игру?",84,154,43,Cream,FontStyle.Bold);
        Write(g,"Старые сохранения останутся.",86,235,23,Cream);
        Write(g,saveCaption,86,277,18,Ash);
        for(int i=0;i<2;i++){
            var r=Area(Page.Confirm,i);
            Stripe(g,r,i==Row,false);
            Write(g,i==0?"Отмена":"Начать заново",r.Left+22,r.Top+29,25,i==Row?Gold:Cream,FontStyle.Bold);
        }
    }
    internal void Render(Graphics g,Size viewport){
        if(viewport.Width<=0 || viewport.Height<=0)return;
        var state=g.Save();
        g.InterpolationMode=InterpolationMode.HighQualityBicubic;
        g.TextRenderingHint=System.Drawing.Text.TextRenderingHint.AntiAliasGridFit;
        Scenery(g,viewport);
        float ds=ScaleFor(viewport);
        g.ScaleTransform(ds,ds);
        g.TranslateTransform(LeftMargin(viewport,ds),TopMargin(viewport,ds));
        Fill(g,Gold,87,55,33,3);
        Write(g,ScreenPage==Page.Home?"ТЕСТОВАЯ СБОРКА    /    0.16":"РАЙОН  1992    /    ПОСЛЕ ДОЖДЯ",132,56,14,Cream,FontStyle.Bold);
        if(Loading){
            Write(g,"РАЙОН",80,145,78,Cream,FontStyle.Bold,"Arial");
            Write(g,"1992",376,145,78,Gold,FontStyle.Bold,"Arial");
            Write(g,"После дождя",88,215,34,Cream,FontStyle.Italic,"Georgia");
            g.SmoothingMode=SmoothingMode.AntiAlias;
            using(var baseRing=new Pen(Color.FromArgb(95,Cream),2.6f))
            using(var active=new Pen(Gold,2.6f)){
                g.DrawEllipse(baseRing,89,621,24,24);
                active.StartCap=active.EndCap=LineCap.Round;
                g.DrawArc(active,89,621,24,24,(float)((spin.ElapsedMilliseconds%1250)*.288),114f);
            }
            Write(g,"Загружается",129,632,22,Cream,FontStyle.Regular);
            g.Restore(state);
            return;
        }
        string hint="↑  ↓     Выбор                 Enter     Подтвердить                 Esc     Назад";
        switch(ScreenPage){
            case Page.Home:
                PaintHome(g);
                hint="↑  ↓     Выбор                 Enter     Подтвердить                 Esc     Выход";
                break;
            case Page.Options:
                PaintOptions(g);
                hint="↑  ↓     Выбор                 ←  →     Изменить                 Esc     Назад";
                break;
            case Page.Controls:
                PaintKeys(g);
                hint=Capturing?"Esc     Отменить назначение":"↑  ↓  ←  →     Выбор                 Enter     Переназначить                 Esc     Назад";
                break;
            case Page.Confirm: PaintConfirm(g);break;
        }
        Write(g,hint,87,683,16,Ash);
        g.Restore(state);
    }
    protected override void OnPaint(PaintEventArgs e){Render(e.Graphics,ClientSize);}
    // Hidden --menu-proof uses the release renderer and the current profile/slot.
    // This path neither starts Unreal nor writes any preferences or game data.
    internal void Proof(string folder){
        Directory.CreateDirectory(folder);
        using(var image=new Bitmap(1920,1080))
        using(var g=Graphics.FromImage(image)){
            foreach(var page in new[]{Page.Home,Page.Options,Page.Controls}){
                if(page!=Page.Home)ShowPage(page,0);
                Render(g,image.Size);
                image.Save(Path.Combine(folder,page+".png"),System.Drawing.Imaging.ImageFormat.Png);
            }
            ScreenPage=Page.Home;Loading=true;
            Render(g,image.Size);
            image.Save(Path.Combine(folder,"Load.png"),System.Drawing.Imaging.ImageFormat.Png);
        }
    }
}

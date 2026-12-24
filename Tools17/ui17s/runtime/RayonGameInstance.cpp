#include "RayonGameInstance.h"
#include "RayonView.h"
#include "Engine/StaticMesh.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "InputCoreTypes.h"
#include "GameFramework/Pawn.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "GameFramework/SaveGame.h"
#include "GameFramework/HUD.h"
#include "GameFramework/GameUserSettings.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkinnedMeshComponent.h"
#include "Sound/SoundWave.h"
#include "Sound/SoundClass.h"
#include "Sound/SoundMix.h"
#include "EnhancedPlayerInput.h"
#include "Containers/Ticker.h"
#include "Misc/ConfigCacheIni.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "Framework/Application/SlateApplication.h"
#include "Framework/Application/IInputProcessor.h"
#include "Widgets/SLeafWidget.h"
#include "Widgets/SNullWidget.h"
#include "Styling/CoreStyle.h"
#include "Rendering/DrawElements.h"
#include "Layout/Clipping.h"
#include "MoviePlayer.h"
#include "UnrealClient.h"
#include "UObject/UnrealType.h"

IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, Rayon1992, "Rayon1992");
DEFINE_LOG_CATEGORY_STATIC(LogRayonUI,Log,All);

namespace {
constexpr TCHAR Section[]=TEXT("Rayon17S");
constexpr TCHAR Block[]=TEXT("/Game/Street/Block");
constexpr TCHAR Entry[]=TEXT("/Engine/Maps/Entry");
FString slotFile(int n){return FString::Printf(TEXT("RayonSlot%d"),n);}
bool flag(const TCHAR* id){return FParse::Param(FCommandLine::Get(),id);}
FString ue(const std::string& s){return FString(UTF8_TO_TCHAR(s.c_str()));}
template<class T> T* prop(UObject* obj,FName key){
    return obj ? FindFProperty<T>(obj->GetClass(),key):nullptr;
}
double readNumber(UObject* obj,FName key,double fallback=0){
    if(auto* f=prop<FNumericProperty>(obj,key)){
        const void* p=f->ContainerPtrToValuePtr<void>(obj);
        return f->IsFloatingPoint()?f->GetFloatingPointPropertyValue(p):double(f->GetSignedIntPropertyValue(p));
    }
    return fallback;
}
bool writeNumber(UObject* obj,FName key,double v){
    if(auto* f=prop<FNumericProperty>(obj,key)){
        auto* p=f->ContainerPtrToValuePtr<void>(obj);
        if(f->IsFloatingPoint())f->SetFloatingPointPropertyValue(p,v);
        else f->SetIntPropertyValue(p,int64(v));
        return true;
    }
    return false;
}
bool getBool(UObject* obj,FName key){
    auto* f=prop<FBoolProperty>(obj,key);return f&&f->GetPropertyValue_InContainer(obj);
}
void setBool(UObject* obj,FName key,bool val){
    if(auto* f=prop<FBoolProperty>(obj,key))f->SetPropertyValue_InContainer(obj,val);
}
void setVar(const TCHAR* name,float v){
    if(auto* cv=IConsoleManager::Get().FindConsoleVariable(name))cv->Set(v,ECVF_SetByConsole);
    else UE_LOG(LogRayonUI,Warning,TEXT("17S.UnknownCVar %s"),name);
}
float readVar(const TCHAR* name){
    auto* cv=IConsoleManager::Get().FindConsoleVariable(name);
    return cv?cv->GetFloat():-1.f;
}
bool legacyTest(){
    return flag(TEXT("RayonMenu"))||flag(TEXT("RayonWay"))||flag(TEXT("RayonWay134"))||
        flag(TEXT("RayonSaves14"))||flag(TEXT("RayonReload"));
}
struct FCanvas17 {
    const FGeometry& geom;
    FSlateWindowElementList& out;
    int32 layer;
    double fit,x,y;
    FCanvas17(const FGeometry& g,FSlateWindowElementList& e,int32 l,int size):
        geom(g),out(e),layer(l){
        auto area=geom.GetLocalSize();
        double unit=std::min(double(area.X)/1600.,double(area.Y)/900.);
        fit=std::max(.0001,unit*std::min(size/100.,1.035));
        x=(area.X-1600*fit)/2;y=(area.Y-900*fit)/2;
    }
    FVector2f pos(double a,double b)const{return FVector2f(float(x+a*fit),float(y+b*fit));}
    static void bounds(const FGeometry& g,int size,double& f,double& x0,double& y0){
        auto a=g.GetLocalSize();
        f=std::max(.0001,std::min(double(a.X)/1600.,double(a.Y)/900.)*std::min(size/100.,1.035));
        x0=(a.X-1600*f)/2; y0=(a.Y-900*f)/2;
    }
    void render(const r17::View& list,const TArray<FSlateBrush>& images,int size){
        const auto* white=FCoreStyle::Get().GetBrush("WhiteBrush");
        for(const auto& item:list.draw){
            ++layer;
            auto r=item.r;
            FVector2f a=pos(r.x,r.y);
            FVector2f b(float(r.w*fit),float(r.h*fit));
            const FSlateBrush* brush=white;
            if(item.kind==r17::Kind::Image){
                if(!images.IsValidIndex(item.weight)||!images[item.weight].GetResourceObject())continue;
                brush=&images[item.weight];
                if(item.weight<3){
                    auto area=geom.GetLocalSize();
                    float full=FMath::Max(float(area.X)/1600.f,float(area.Y)/900.f);
                    b=FVector2f(1600*full,900*full);
                    a=FVector2f((float(area.X)-b.X)*.5f,(float(area.Y)-b.Y)*.5f);
                }
            }else if(item.kind==r17::Kind::Fill&&r.w==1600&&r.h==900){
                a=FVector2f::ZeroVector;b=FVector2f(geom.GetLocalSize());
            }
            auto c=item.color;
            FLinearColor tint=FLinearColor::FromSRGBColor(FColor(uint8(c>>16),uint8(c>>8),uint8(c),255));
            tint.A=float(item.alpha);
            auto pg=geom.ToPaintGeometry(b,FSlateLayoutTransform(a));
            switch(item.kind){
                case r17::Kind::Clip:out.PushClip(FSlateClippingZone(pg));break;
                case r17::Kind::EndClip:out.PopClip();break;
                case r17::Kind::Text:{
                    float px=float(item.size*fit*(size>104?1.+(size-104)*.004:1.));
                    auto font=FCoreStyle::GetDefaultFontStyle(item.weight?"Bold":"Regular",FMath::Max(1,FMath::RoundToInt(px*.75f)));
                    FSlateDrawElement::MakeText(out,layer,geom.ToPaintGeometry(FVector2f(float(1600*fit),px*2),FSlateLayoutTransform(a)),
                        ue(item.text),font,ESlateDrawEffect::None,tint);break;
                }
                case r17::Kind::Line:{
                    TArray<FVector2f> ends{a,pos(r.w,r.h)};
                    FSlateDrawElement::MakeLines(out,layer,geom.ToPaintGeometry(),ends,ESlateDrawEffect::None,tint,true,float(item.size*fit));
                    break;
                }
                default:FSlateDrawElement::MakeBox(out,layer,pg,brush,ESlateDrawEffect::None,tint); break;
            }
        }
    }
};
// Loading thread receives a snapshot. It never consults a World or a controller.
class SRayonLoading final : public SLeafWidget {
    TArray<FSlateBrush> images;
    double start=0;
public:
    SLATE_BEGIN_ARGS(SRayonLoading){} SLATE_END_ARGS()
    void Construct(const FArguments&,const TArray<FSlateBrush>& art){images=art;start=FPlatformTime::Seconds();SetCanTick(true);}
    virtual FVector2D ComputeDesiredSize(float)const override{return FVector2D(1600,900);}
    virtual void Tick(const FGeometry&,double,float) override{Invalidate(EInvalidateWidgetReason::Paint);}
    virtual int32 OnPaint(const FPaintArgs&,const FGeometry& g,const FSlateRect&,FSlateWindowElementList& e,int32 l,const FWidgetStyle&,bool)const override{
        r17::View v;v.loading(FPlatformTime::Seconds()-start);
        FCanvas17 canvas(g,e,l,100);canvas.render(v,images,100);return canvas.layer;
    }
};
}

class FRayonSession final : public IInputProcessor, public TSharedFromThis<FRayonSession> {
public:
    TWeakObjectPtr<URayonGameInstance> owner;
    TWeakObjectPtr<UWorld> attached;
    TWeakObjectPtr<UEnhancedPlayerInput> tracked;
    TWeakObjectPtr<UAudioComponent> heldRadio;
    FInputAxisProperties mouseX,mouseY;
    TArray<FSlateBrush> art;
    r17::Model model;
    r17::View view;
    FTSTicker::FDelegateHandle ticker;
    FDelegateHandle pre;
    bool firstPaint=false,announced=false,pressed=false,busy=false;
    int currentCap=-1,probe=0,savePending=-1;
    double last=0,saveAt=0,loadStart=0;
    r17::Hot down{{0,0,0,0},r17::Action::None};
    explicit FRayonSession(URayonGameInstance* gi):owner(gi){}
    UWorld* world()const{return owner.IsValid()?owner->GetWorld():nullptr;}
    APlayerController* pc()const{return world()?world()->GetFirstPlayerController():nullptr;}
    AHUD* hud()const{return pc()?pc()->GetHUD():nullptr;}
    void init();
    void shutdown();
    bool step(float);
    void before(const FString&);
    void loadOptions();
    void graphics(const r17::Profile&,bool display);
    void applyRuntime();
    void saveOptions();
    void limit();
    void readSlots();
    void audio(bool active);
    void open(bool pause);
    void run(r17::Action,int=0);
    void travel(int);
    void back();
    void restore(bool);
    virtual void Tick(const float,FSlateApplication&,TSharedRef<ICursor>)override{}
    virtual bool HandleKeyDownEvent(FSlateApplication&,const FKeyEvent&)override;
    virtual bool HandleKeyUpEvent(FSlateApplication&,const FKeyEvent&)override{return false;}
};

class SRayonSurface final : public SLeafWidget {
    TWeakPtr<FRayonSession> session;
    r17::Point local(const FGeometry& g,const FPointerEvent& ev,FRayonSession& s)const{
        auto p=g.AbsoluteToLocal(ev.GetScreenSpacePosition());double f,x,y;
        FCanvas17::bounds(g,s.model.opts.saved[r17::Scale],f,x,y);return {(p.X-x)/f,(p.Y-y)/f};
    }
public:
    SLATE_BEGIN_ARGS(SRayonSurface){} SLATE_END_ARGS()
    void Construct(const FArguments&,TSharedPtr<FRayonSession> s){session=s;SetCanTick(true);}
    virtual FVector2D ComputeDesiredSize(float)const override{return FVector2D(0,0);}
    virtual bool SupportsKeyboardFocus()const override{return true;}
    virtual void Tick(const FGeometry&,double,float)override{Invalidate(EInvalidateWidgetReason::Paint);}
    virtual int32 OnPaint(const FPaintArgs&,const FGeometry& g,const FSlateRect&,FSlateWindowElementList& e,int32 l,const FWidgetStyle&,bool)const override{
        if(auto s=session.Pin()){
            int scale=s->model.opts.saved[r17::Scale];
            s->view.paint(s->model);
            FCanvas17 canvas(g,e,l,scale);canvas.render(s->view,s->art,scale);
            if(s->model.page==r17::Page::Home)s->firstPaint=true;
            return canvas.layer;
        }
        return l;
    }
    virtual FReply OnMouseMove(const FGeometry& g,const FPointerEvent& ev)override{
        if(auto s=session.Pin()){
            auto& m=s->model;m.pointer=local(g,ev,*s);m.map.move(m.pointer);
        }
        return FReply::Handled();
    }
    virtual FReply OnMouseButtonDown(const FGeometry& g,const FPointerEvent& ev)override{
        if(auto s=session.Pin()){
            auto& m=s->model;auto p=m.pointer=local(g,ev,*s);
            if(ev.GetEffectingButton()==EKeys::RightMouseButton){
                if(m.page==r17::Page::Map&&r17::chart.has(p))s->run(r17::Action::Clear);
                return FReply::Handled();
            }
            if(ev.GetEffectingButton()!=EKeys::LeftMouseButton)return FReply::Handled();
            if(m.page==r17::Page::Map)m.map.down(p);
            s->pressed=false;
            for(auto& h:s->view.hits)if(h.r.has(p)){s->pressed=true;s->down=h;break;}
            return FReply::Handled().CaptureMouse(SharedThis(this));
        }
        return FReply::Unhandled();
    }
    virtual FReply OnMouseButtonUp(const FGeometry& g,const FPointerEvent& ev)override{
        if(ev.GetEffectingButton()!=EKeys::LeftMouseButton)return FReply::Handled();
        if(auto s=session.Pin()){
            auto& m=s->model;auto p=m.pointer=local(g,ev,*s);
            if(m.page==r17::Page::Map&&m.map.up(p))m.point(p);
            if(s->pressed&&s->down.r.has(p))s->run(s->down.a,s->down.id);
            s->pressed=false;
        }
        return FReply::Handled().ReleaseMouseCapture();
    }
    virtual void OnMouseCaptureLost(const FCaptureLostEvent&)override{
        if(auto s=session.Pin()){s->pressed=false;s->model.map.held=false;s->model.map.pan=false;}
    }
    virtual FReply OnMouseWheel(const FGeometry& g,const FPointerEvent& ev)override{
        if(auto s=session.Pin()){
            auto& m=s->model;
            if(m.page==r17::Page::Map)m.map.zoom(local(g,ev,*s),ev.GetWheelDelta());
            if(m.page==r17::Page::Settings)m.opts.scroll(ev.GetWheelDelta()>0?-2:2);
        }
        return FReply::Handled();
    }
};

TSharedRef<SWidget> URayonMenuWidget::RebuildWidget(){
    if(auto* gi=Cast<URayonGameInstance>(GetGameInstance())){
        if(gi->Session.IsValid())return SNew(SRayonSurface,gi->Session);
    }
    return SNullWidget::NullWidget;
}
void URayonGameInstance::Init(){
    Super::Init();
    if(IsRunningCommandlet()||IsRunningDedicatedServer()||legacyTest()||!FSlateApplication::IsInitialized())return;
    Session=MakeShared<FRayonSession>(this);
    Session->init();
}
void URayonGameInstance::Shutdown(){
    if(Session){Session->shutdown();Session.Reset();}
    Super::Shutdown();
}

void FRayonSession::init(){
    auto* gi=owner.Get();
    for(auto path:{TEXT("/Game/UI17S/Yard.Yard"),TEXT("/Game/UI17S/Garages.Garages"),TEXT("/Game/UI17S/Ring.Ring")}){
        auto* tex=LoadObject<UTexture2D>(nullptr,path);
        gi->Pictures.Add(tex);
        FSlateBrush b;b.DrawAs=ESlateBrushDrawType::Image;b.SetResourceObject(tex);art.Add(b);
    }
    gi->Song=LoadObject<USoundWave>(nullptr,TEXT("/Game/UI17S/Menu.Menu"));
    gi->Mix=LoadObject<USoundMix>(nullptr,TEXT("/Game/UI17S/MX_Menu.MX_Menu"));
    for(auto bus:{TEXT("Music"),TEXT("Radio"),TEXT("Speech"),TEXT("Fx"),TEXT("Ambient")}){
        gi->Buses.Add(LoadObject<USoundClass>(nullptr,*FString::Printf(TEXT("/Game/UI17S/SC_%s.SC_%s"),bus,bus)));
    }
    loadOptions();
    FSlateApplication::Get().RegisterInputPreProcessor(AsShared(),0);
    ticker=FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateSP(AsShared(),&FRayonSession::step));
    pre=FCoreUObjectDelegates::PreLoadMap.AddSP(AsShared(),&FRayonSession::before);
}
void FRayonSession::shutdown(){
    if(model.opts.deadline>0&&GEngine)restore(false);
    if(FSlateApplication::IsInitialized())FSlateApplication::Get().UnregisterInputPreProcessor(AsShared());
    FTSTicker::GetCoreTicker().RemoveTicker(ticker);
    FCoreUObjectDelegates::PreLoadMap.Remove(pre);
    if(owner.IsValid()&&IsValid(owner->Theme))owner->Theme->Stop();
}
void FRayonSession::before(const FString& path){
    if(!path.Contains(Block)||!IsMoviePlayerEnabled())return;
    loadStart=FPlatformTime::Seconds();
    FLoadingScreenAttributes args;
    args.bAutoCompleteWhenLoadingCompletes=true;args.MinimumLoadingScreenDisplayTime=0;
    args.WidgetLoadingScreen=SNew(SRayonLoading,art);
    GetMoviePlayer()->SetupLoadingScreen(args);
}

void FRayonSession::loadOptions(){
    auto& o=model.opts;
    auto* us=GEngine->GetGameUserSettings();
    auto wh=us->GetScreenResolution();
    auto desk=us->GetDesktopResolution();
    if(wh.X<=0||wh.Y<=0)wh=desk;
    TArray<FIntPoint> modes;
    UKismetSystemLibrary::GetSupportedFullscreenResolutions(modes);
    modes.AddUnique(wh);modes.AddUnique(desk);
    o.sizes.clear();
    for(auto res:modes)if(res.X>=800&&res.Y>=600)o.sizes.emplace_back(res.X,res.Y);
    if(o.sizes.empty())o.sizes.emplace_back(1280,720);
    std::sort(o.sizes.begin(),o.sizes.end());
    o.sizes.erase(std::unique(o.sizes.begin(),o.sizes.end()),o.sizes.end());
    // Store absolute dimensions: the OS can enumerate modes in a different order.
    int w=wh.X,h=wh.Y;
    GConfig->GetInt(Section,TEXT("Width"),w,GGameUserSettingsIni);
    GConfig->GetInt(Section,TEXT("Height"),h,GGameUserSettingsIni);
    for(int i=0;i<int(o.sizes.size());i++)if(o.sizes[i]==std::make_pair(w,h))o.saved[r17::Resolution]=i;
    o.saved[r17::Mode]=int(us->GetFullscreenMode());
    // Import prior launcher controls without writing Options.ini or user slots.
    TArray<FString> lines;
    if(FFileHelper::LoadFileToStringArray(lines,*(FPaths::ProjectSavedDir()/TEXT("Options.ini")))){
        for(const auto& l:lines){
            FString k,v;if(!l.Split(TEXT("="),&k,&v))continue;
            if(k==TEXT("bindings")&&v.Len()==10)for(int j=0;j<10;j++)o.saved[r17::BindFirst+j]=int(v[j]);
            if(k==TEXT("volume")&&v.IsNumeric())o.saved[r17::Volume]=FCString::Atoi(*v);
            if(k==TEXT("quality")&&v.IsNumeric()){
                o.set(r17::Quality,FMath::Clamp(FCString::Atoi(*v),1,3));
                for(int j=r17::Quality;j<=r17::AO;j++)o.saved[j]=o.draft[j];
            }
        }
    }
    for(int i=1;i<r17::Total;i++)GConfig->GetInt(Section,UTF8_TO_TCHAR(r17::items[i].id),o.saved[i],GGameUserSettingsIni);
    o.validate();o.switchTab(0);
}
void FRayonSession::saveOptions(){
    auto& o=model.opts;
    auto res=o.sizes[o.saved[r17::Resolution]];
    auto* us=GEngine->GetGameUserSettings();
    us->SetFrameRateLimit(float(o.saved[r17::GameFPS]));
    us->SaveSettings();
    GConfig->SetInt(Section,TEXT("Width"),res.first,GGameUserSettingsIni);
    GConfig->SetInt(Section,TEXT("Height"),res.second,GGameUserSettingsIni);
    for(int i=1;i<r17::Total;i++)GConfig->SetInt(Section,UTF8_TO_TCHAR(r17::items[i].id),o.saved[i],GGameUserSettingsIni);
    GConfig->Flush(false,GGameUserSettingsIni);
}
void FRayonSession::limit(){
    bool focused=FSlateApplication::IsInitialized()&&FSlateApplication::Get().IsActive();
    int n=r17::cap(model.opts.saved,!model.inWorld,model.page!=r17::Page::Play,focused);
    if(n==currentCap)return;
    currentCap=n;
    if(auto* var=IConsoleManager::Get().FindConsoleVariable(TEXT("t.MaxFPS")))
        var->Set(float(n),ECVF_SetByGameSetting);
    UE_LOG(LogRayonUI,Display,TEXT("17S.Limit t.MaxFPS=%g r.VSync=%d"),readVar(TEXT("t.MaxFPS")),int(readVar(TEXT("r.VSync"))));
}
void FRayonSession::graphics(const r17::Profile& v,bool display){
    using namespace r17;
    auto* us=GEngine->GetGameUserSettings();
    if(display&&!flag(TEXT("RayonCapture"))&&!flag(TEXT("RayonMenuProbe"))&&!flag(TEXT("RayonBench"))){
        auto res=model.opts.sizes[v[Resolution]];
        us->SetFullscreenMode(EWindowMode::Type(v[Mode]));
        us->SetScreenResolution(FIntPoint(res.first,res.second));
        us->ApplyResolutionSettings(false);
    }
    us->SetVSyncEnabled(v[Sync]!=0);
    us->SetFrameRateLimit(float(v[GameFPS]));
    us->SetResolutionScaleValueEx(float(v[ResolutionScale]));
    us->SetTextureQuality(v[Texture]);us->SetShadowQuality(v[Shadow]);
    us->SetGlobalIlluminationQuality(v[Lighting]);us->SetReflectionQuality(v[Reflection]);
    us->SetFoliageQuality(v[Plants]);us->SetViewDistanceQuality(v[ViewDistance]);
    us->SetVisualEffectQuality(v[Effects]);us->SetPostProcessingQuality(v[Post]);
    us->SetAntiAliasingQuality(v[AA]);us->ApplyNonResolutionSettings();
    // 17R has explicit DX11 overrides. Do not rely solely on Scalability groups.
    auto tier=[&](const TCHAR* key,int field,float a,float b,float c,float d){
        const float levels[]={a,b,c,d};setVar(key,levels[v[field]]);
    };
    setVar(TEXT("r.ScreenPercentage"),float(v[ResolutionScale]));
    setVar(TEXT("r.MaxAnisotropy"),float(1<<v[AF]));
    setVar(TEXT("r.TonemapperGamma"),v[Gamma]*.01f);
    setVar(TEXT("r.Color.Mid"),v[Bright]*.005f);
    tier(TEXT("r.Streaming.MipBias"),Texture,2,1,0,0);
    tier(TEXT("r.Streaming.Boost"),Texture,.85f,1,1.22f,1.5f);
    tier(TEXT("r.ShadowQuality"),Shadow,1,2,3,4);
    tier(TEXT("r.Shadow.MaxCSMResolution"),Shadow,512,1024,2048,3072);
    tier(TEXT("r.Shadow.CSM.MaxCascades"),Shadow,1,1,2,3);
    tier(TEXT("r.ContactShadows"),Lighting,0,0,1,1);
    tier(TEXT("r.TranslucencyLightingVolume.Dim"),Lighting,16,20,24,40);
    tier(TEXT("r.SSR.Quality"),Reflection,0,1,2,3);
    tier(TEXT("r.SSR.HalfResSceneColor"),Reflection,1,1,0,0);
    tier(TEXT("foliage.LODDistanceScale"),Plants,.5f,.8f,1,1.4f);
    tier(TEXT("r.ViewDistanceScale"),ViewDistance,.55f,.8f,1,1.5f);
    tier(TEXT("r.SkeletalMeshLODBias"),Actors,2,1,0,-1);
    if(IConsoleManager::Get().FindConsoleVariable(TEXT("r.HairStrands.SkyLighting.SampleCount")))
        tier(TEXT("r.HairStrands.SkyLighting.SampleCount"),Hair,2,4,8,16);
    tier(TEXT("r.BloomQuality"),Post,0,2,3,4);
    tier(TEXT("r.AntiAliasingMethod"),AA,0,1,1,2);
    tier(TEXT("r.FXAA.Quality"),AA,0,2,5,5);
    setVar(TEXT("r.MotionBlurQuality"),v[Blur]?3.f:0.f);
    setVar(TEXT("r.MotionBlur.Amount"),v[Blur]?.35f:0.f);
    tier(TEXT("r.AmbientOcclusionLevels"),AO,0,1,1,2);
    tier(TEXT("r.AmbientOcclusionMaxQuality"),AO,0,30,55,80);
    UGameplayStatics::SetSubtitlesEnabled(v[Subs]!=0);
    currentCap=-1;limit();
}
void FRayonSession::applyRuntime(){
    const auto& v=model.opts.saved;
    auto* gi=owner.Get();
    if(gi->Mix){
        for(int i=0;i<gi->Buses.Num();i++)if(gi->Buses[i]){
            float level=.0001f*v[r17::Volume]*v[r17::Music+i];
            if(i>0&&model.inWorld&&UGameplayStatics::IsGamePaused(world()))level=0.f;
            UGameplayStatics::SetSoundMixClassOverride(world(),gi->Mix,gi->Buses[i],level,1.f,.23f,true);
        }
    }
    if(!model.inWorld||!hud())return;
    AHUD* bp=hud();
    setBool(bp,TEXT("NativeHideMini17S"),!v[r17::Mini]);
    writeNumber(bp,TEXT("Gain134"),1.);
    for(int i=0;i<10;i++){
        FName field(*FString::Printf(TEXT("Bind%c134"),TCHAR(r17::keys[i])));
        if(auto* p=prop<FStructProperty>(bp,field)){
            if(p->Struct==FKey::StaticStruct()){
                FName name(*FString::Chr(TCHAR(v[r17::BindFirst+i])));
                *p->ContainerPtrToValuePtr<FKey>(bp)=FKey(name);
            }
        }
    }
    auto* input=Cast<UEnhancedPlayerInput>(pc()->PlayerInput);
    bool axis=false;
    if(input){
        if(tracked.Get()!=input){
            tracked=input;
            input->GetAxisProperties(EKeys::MouseX,mouseX);
            input->GetAxisProperties(EKeys::MouseY,mouseY);
        }
        auto x=mouseX,y=mouseY;
        x.Sensitivity*=float(v[r17::Mouse])*.01f;
        y.Sensitivity*=float(v[r17::Mouse])*.01f;
        if(v[r17::Invert])y.bInvert=!y.bInvert;
        input->SetAxisProperties(EKeys::MouseX,x);
        input->SetAxisProperties(EKeys::MouseY,y);
        axis=true;
    }
    writeNumber(bp,TEXT("NativeDrive17S"),double(v[r17::Drive])/(axis?v[r17::Mouse]:100));
    writeNumber(bp,TEXT("NativeY17S"),(!axis&&v[r17::Invert])?-1.:1.);
    // The local fleet and some hair pieces use static meshes even on characters.
    // Apply LOD overrides once per map / settings change, not on Tick.
    for(TActorIterator<AActor> it(world());it;++it){
        TInlineComponentArray<UStaticMeshComponent*> comps;
        it->GetComponents(comps);
        for(auto* mesh:comps){
            if(!mesh||!mesh->GetStaticMesh())continue;
            const FString n=mesh->GetStaticMesh()->GetName();
            int key=-1;
            if(n.Contains(TEXT("VAZ"))||n.Contains(TEXT("Cabin17"))||n.Contains(TEXT("Saloon"))||
               n.Contains(TEXT("Parked"))||n.Contains(TEXT("Seven17"))||n.Contains(TEXT("Fleet17")))key=r17::Cars;
            else if(n.Contains(TEXT("Hair"))||n.Contains(TEXT("Brow17")))key=r17::Hair;
            else if(n.Contains(TEXT("Canopy17"))||n.Contains(TEXT("Sward17")))key=r17::Plants;
            if(key<0)continue;
            const int level=v[key];
            mesh->SetForcedLodModel(level==3?1:level==2?0:3-level);
            mesh->StreamingDistanceMultiplier=level==3?1.5f:level==2?1.f:level==1?.8f:.55f;
            mesh->MarkRenderStateDirty();
        }
    }
}
void FRayonSession::audio(bool active){
    auto* gi=owner.Get();
    if(!active){
        if(IsValid(gi->Theme)){gi->Theme->Stop();gi->Theme=nullptr;}
        return;
    }
    if(!gi->Song||IsValid(gi->Theme))return;
    gi->Theme=UGameplayStatics::SpawnSound2D(world(),gi->Song,1.f,1.f,0.f,nullptr,false,true);
    if(gi->Theme)gi->Theme->bIsUISound=true;
}
void FRayonSession::readSlots(){
    model.latest=-1;
    FDateTime newest=FDateTime::MinValue();
    for(int i=0;i<6;i++){
        auto file=slotFile(i);auto& s=model.slots[i];s={};
        s.exists=UGameplayStatics::DoesSaveGameExist(file,0);
        if(!s.exists)continue;
        auto* record=UGameplayStatics::LoadGameFromSlot(file,0);
        if(!record||record->GetClass()->GetPathName()!=TEXT("/Game/Logic/BP_YardOptions.BP_YardOptions_C")||
           readNumber(record,TEXT("StoryVersion"))!=140)continue;
        s.valid=true;
        const FString path=FPaths::ProjectSavedDir()/TEXT("SaveGames")/(file+TEXT(".sav"));
        auto t=IFileManager::Get().GetTimeStamp(*path);
        if(auto* f=prop<FStrProperty>(record,TEXT("StoryLabel14")))s.time=TCHAR_TO_UTF8(*f->GetPropertyValue_InContainer(record));
        if(s.time.empty())s.time=TCHAR_TO_UTF8(*t.ToString(TEXT("%d.%m.%Y  %H:%M")));
        if(model.latest<0||t>newest){model.latest=i;newest=t;}
    }
}


void FRayonSession::open(bool pause){
    auto* player=pc();auto* gi=owner.Get();
    if(!player||!gi||!gi->Menu)return;
    if(model.inWorld){
        if(!UGameplayStatics::SetGamePaused(world(),pause)&&UGameplayStatics::IsGamePaused(world())!=pause)return;
        // The radio uses SpawnSound2D and may be flagged as UI audio by the
        // engine, so explicitly pause the very same component, never replay it.
        if(pause){
            heldRadio.Reset();
            if(auto* field=prop<FObjectPropertyBase>(hud(),TEXT("Radio135"))){
                auto* radio=Cast<UAudioComponent>(field->GetObjectPropertyValue_InContainer(hud()));
                if(IsValid(radio)&&radio->GetPlayState()==EAudioComponentPlayState::Playing){
                    heldRadio=radio;radio->SetPaused(true);
                }
            }
        }else if(heldRadio.IsValid()){
            heldRadio->SetPaused(false);heldRadio.Reset();
        }
        for(int i=1;i<gi->Buses.Num();i++)if(gi->Mix&&gi->Buses[i]){
            auto& v=model.opts.saved;
            float target=pause?0.f:.0001f*v[r17::Volume]*v[r17::Music+i];
            UGameplayStatics::SetSoundMixClassOverride(world(),gi->Mix,gi->Buses[i],target,1.f,pause?.04f:.25f,true);
        }
        UE_LOG(LogRayonUI,Display,TEXT("17S.World.Paused.%d"),int(UGameplayStatics::IsGamePaused(world())));
    }
    bool ui=pause||!model.inWorld;
    model.show(ui?(model.inWorld?r17::Page::Pause:r17::Page::Home):r17::Page::Play);
    model.pointer={-1,-1};pressed=false;
    player->bShowMouseCursor=ui;
    if(player->PlayerInput)player->PlayerInput->FlushPressedKeys();
    if(ui){
        gi->Menu->ActivateWidget();
        gi->Menu->SetVisibility(ESlateVisibility::Visible);
        FInputModeUIOnly mode;mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
        mode.SetWidgetToFocus(gi->Menu->TakeWidget());player->SetInputMode(mode);
    }else{
        gi->Menu->DeactivateWidget();
        gi->Menu->SetVisibility(ESlateVisibility::HitTestInvisible);
        player->SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(true));
    }
    audio(ui);limit();
}
bool FRayonSession::step(float){
    if(!owner.IsValid())return false;
    auto* gi=owner.Get();
    double now=FPlatformTime::Seconds(),dt=last?now-last:0.;last=model.now=now;
    if(!world()||!world()->HasBegunPlay()||!pc()||!gi->GetGameViewportClient())return true;
    if(attached.Get()!=world()){
        const auto path=world()->GetOutermost()->GetName();
        if(!path.EndsWith(TEXT("/Block"))&&!path.EndsWith(TEXT("/Entry")))return true;
        model.inWorld=path.EndsWith(TEXT("/Block"));
        if(model.inWorld&&!hud())return true;
        attached=world();busy=false;heldRadio.Reset();
        firstPaint=announced=false;savePending=-1;probe=0;model.hasGoal=false;
        if(IsValid(gi->Menu))gi->Menu->RemoveFromParent();
        gi->Menu=CreateWidget<URayonMenuWidget>(pc(),URayonMenuWidget::StaticClass());
        if(!gi->Menu){UE_LOG(LogRayonUI,Error,TEXT("Failed to create RayonMenuWidget"));return false;}
        gi->Menu->SetIsFocusable(true);
        gi->Menu->AddToViewport(120);
        if(gi->Mix)UGameplayStatics::PushSoundMixModifier(world(),gi->Mix);
        if(model.inWorld){
            if(loadStart>0){
                model.fadeIndex=int((now-loadStart)/4.3)%3;
                model.fadeUntil=now+.25;loadStart=0;
            }
            if(art.Num()<4){
                auto* plan=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Surface/Maps/NavPlan15.NavPlan15"));
                gi->Pictures.Add(plan);FSlateBrush b;b.DrawAs=ESlateBrushDrawType::Image;b.SetResourceObject(plan);art.Add(b);
            }
            model.places.resize(5);
            TArray<AActor*> list;
            UGameplayStatics::GetAllActorsWithTag(world(),TEXT("UI17S.POI"),list);
            for(auto* a:list)for(int icon=5;icon<=7;icon++){
                if(!a->ActorHasTag(FName(*FString::Printf(TEXT("UI17S.Icon.%d"),icon))))continue;
                auto p=a->GetActorLocation();
                model.places.push_back({{p.Y,-p.X},icon==5?"Продукты":icon==6?"Гаражи":"Остановка",icon});
            }
        }else readSlots();
        graphics(model.opts.saved,false);applyRuntime();open(false);
    }
    if(!FSlateApplication::Get().IsActive()){model.map.held=model.map.pan=false;pressed=false;}
    if(!announced&&firstPaint){
        UE_LOG(LogRayonUI,Display,TEXT("17S.Menu.Ready"));announced=true;
    }
    if(announced&&flag(TEXT("RayonMenuProbe"))&&++probe==3)FPlatformMisc::RequestExit(false);
    if(model.opts.expired(now))restore(false);
    if(dt>.0001&&dt<1)model.fps=model.fps>0?model.fps*.9+.1/dt:1./dt;
    model.map.tick(dt);
    if(model.page==r17::Page::Pause||model.page==r17::Page::Home){
        int row=model.pointer.x>=0?-1:model.selected;
        if(model.pointer.x>=0)for(size_t i=0;i<view.hits.size();i++)if(view.hits[i].r.has(model.pointer))row=int(i);
        model.hover(row,dt);
    }
    limit();
    if(!model.inWorld||busy||!hud())return true;
    if(savePending>=0){
        if(readNumber(hud(),TEXT("NativeSave17S"))==0){
            int result=int(readNumber(hud(),TEXT("SlotNotice14")));
            readSlots();
            model.notice=result==1&&model.slots[savePending].valid?"Игра сохранена":"Не удалось сохранить игру";
            savePending=-1;
        }else if(now-saveAt>3){
            writeNumber(hud(),TEXT("NativeSave17S"),0);savePending=-1;model.notice="Нет ответа от системы сохранений";
        }
    }
    if(model.page==r17::Page::Play||model.page==r17::Page::Map){
        int mode=int(readNumber(hud(),TEXT("UseMode")));
        model.driving=mode>=2&&mode<=4;
        AActor* actor=pc()->GetPawn();
        if(model.driving){
            if(auto* f=prop<FObjectPropertyBase>(hud(),TEXT("Saloon")))
                if(auto* car=Cast<AActor>(f->GetObjectPropertyValue_InContainer(hud())))actor=car;
        }
        if(IsValid(actor)){
            auto loc=actor->GetActorLocation();model.player={loc.Y,-loc.X};
            model.yaw=pc()->PlayerCameraManager?pc()->PlayerCameraManager->GetCameraRotation().Yaw:actor->GetActorRotation().Yaw;
        }
        if(model.page==r17::Page::Play){
            model.hasGoal=getBool(hud(),TEXT("WayOn"));
            if(model.hasGoal)model.goal={readNumber(hud(),TEXT("WayEast")),readNumber(hud(),TEXT("WaySouth"))};
        }
    }
    return true;
}
void FRayonSession::travel(int slot){
    if(busy||savePending>=0)return;
    if(slot>=0){
        readSlots();
        if(slot>=6||!model.slots[slot].valid){model.notice="Сохранение недоступно";return;}
    }
    busy=true;audio(false);model.show(r17::Page::Loading);
    UGameplayStatics::OpenLevel(world(),FName(Block),true,slot<0?FString():FString::Printf(TEXT("Resume14=%d"),slot+1));
}
void FRayonSession::restore(bool keep){
    auto* us=GEngine->GetGameUserSettings();
    if(keep){
        us->ConfirmVideoMode();model.opts.finish(true);
    }else{
        us->RevertVideoMode();model.opts.finish(false);graphics(model.opts.saved,true);
    }
    model.show(r17::Page::Settings);
    model.notice=keep?"Настройки сохранены":"Восстановлены прежние параметры";
}
void FRayonSession::back(){
    using namespace r17;
    if(model.opts.edit>=0){model.opts.edit=-1;return;}
    if(model.opts.deadline>0){restore(false);return;}
    switch(model.page){
        case Page::Home:model.ask(Action::Quit);break;
        case Page::Pause:open(false);break;
        case Page::Confirm:model.show(model.previous);break;
        case Page::Play:open(true);break;
        case Page::Loading:break;
        case Page::Map:
            if(hud()){
                writeNumber(hud(),TEXT("WayEast"),model.goal.x);
                writeNumber(hud(),TEXT("WaySouth"),model.goal.y);
                setBool(hud(),TEXT("WayOn"),model.hasGoal);
            }
            model.show(Page::Pause);break;
        case Page::Load:case Page::Save:model.show(model.inWorld?Page::Game:Page::Home);break;
        default:model.opts.finish(false);model.show(model.inWorld?Page::Pause:Page::Home);break;
    }
}
void FRayonSession::run(r17::Action a,int id){
    using namespace r17;
    auto& o=model.opts;
    if(busy||savePending>=0)return;
    if((a!=Action::Edit||id!=o.edit)&&fpsField(o.edit))o.input('\r');
    if(a!=Action::Edit)o.edit=-1;
    model.notice.clear();
    switch(a){
        case Action::None:return;
        case Action::Back:case Action::Cancel:case Action::Reject:back();break;
        case Action::Resume:if(model.inWorld)open(false);else if(model.latest>=0)travel(model.latest);break;
        case Action::NewGame:if(model.latest>=0)model.ask(a);else travel(-1);break;
        case Action::Home:case Action::Quit:model.ask(a);break;
        case Action::Game:model.show(Page::Game);break;
        case Action::Load:case Action::Save:readSlots();model.show(a==Action::Load?Page::Load:Page::Save);break;
        case Action::Slot:if(model.page==Page::Save)model.ask(Action::Save,id);else travel(id);break;
        case Action::Settings:o.finish(false);o.switchTab(0);model.show(Page::Settings);break;
        case Action::Map:model.map=Chart{};model.show(Page::Map);break;
        case Action::Focus:model.map.focus(model.player);break;
        case Action::POI:model.goal=model.places[id].pos;model.hasGoal=true;model.map.focus(model.goal);break;
        case Action::Clear:model.hasGoal=false;break;
        case Action::Tab:o.switchTab(id);break;
        case Action::Plus:case Action::Minus:o.change(id,a==Action::Plus?1:-1);break;
        case Action::Edit:
            if(o.edit==id)break;
            if(fpsField(id)||(id>=BindFirst&&id<=BindLast))o.beginEdit(id);
            else o.set(id,o.draft[id]>=items[id].hi||(id==Quality&&o.draft[id]>=3)||
                        (id==Resolution&&o.draft[id]+1>=int(o.sizes.size()))?items[id].lo:o.draft[id]+items[id].step);
            break;
        case Action::Keys:Options::resetKeys(o.draft);break;
        case Action::Reset:o.draft=defaults();o.draft[Resolution]=o.saved[Resolution];break;
        case Action::Apply:
            if(o.begin(FPlatformTime::Seconds())){
                // Do not save an unconfirmed video mode. Keep unrelated draft
                // changes pending until the user accepts the new display.
                auto* us=GEngine->GetGameUserSettings();us->ConfirmVideoMode();
                auto s=o.sizes[o.draft[Resolution]];
                us->SetScreenResolution(FIntPoint(s.first,s.second));
                us->SetFullscreenMode(EWindowMode::Type(o.draft[Mode]));us->ApplyResolutionSettings(false);
                model.ask(Action::Apply);
            }else{
                o.finish(true);graphics(o.saved,false);applyRuntime();saveOptions();model.notice="Настройки сохранены";
            }
            break;
        case Action::Accept:
            if(model.question==Action::Apply){
                restore(true);graphics(o.saved,false);applyRuntime();saveOptions();
            }else if(model.question==Action::Quit){
                UKismetSystemLibrary::QuitGame(world(),pc(),EQuitPreference::Quit,false);
            }else if(model.question==Action::Home){
                audio(false);busy=true;model.show(Page::Loading);
                UGameplayStatics::OpenLevel(world(),FName(Entry),true);
            }else if(model.question==Action::NewGame)travel(-1);
            else if(model.question==Action::Save){
                model.show(Page::Save);
                if(model.slot>=1&&model.slot<=5&&writeNumber(hud(),TEXT("NativeSave17S"),model.slot)){
                    savePending=model.slot;saveAt=FPlatformTime::Seconds();model.notice="Сохранение…";
                }else model.notice="Не удалось записать ячейку";
            }
            break;
    }
}
bool FRayonSession::HandleKeyDownEvent(FSlateApplication&,const FKeyEvent& ev){
    using namespace r17;
    if(!owner.IsValid()||!owner->Menu||!pc()||ev.IsAltDown()||ev.IsCommandDown())return false;
    FKey key=ev.GetKey();
    if(key==EKeys::F9&&flag(TEXT("RayonCapture"))&&!ev.IsRepeat()){
        UE_LOG(LogRayonUI,Display,TEXT("17S.Capture.Page.%d.Goal.%d"),int32(model.page),int32(model.hasGoal));
        FScreenshotRequest::RequestScreenshot(true);return true;
    }
    if(busy)return false;
    if(model.page==Page::Play){
        if(key==EKeys::Escape){if(!ev.IsRepeat())open(true);return true;}
        if(key==FKey(FName(*FString::Chr(TCHAR(model.opts.saved[BindFirst+8]))))){
            if(!ev.IsRepeat()){open(true);if(model.page==Page::Pause)run(Action::Map);}
            return true;
        }
        return false;
    }
    auto& o=model.opts;
    if(key==EKeys::Escape){if(!ev.IsRepeat())back();return true;}
    if(o.edit>=0){
        if(key==EKeys::Enter){o.input('\r');return true;}
        if(key==EKeys::BackSpace){o.input('\b');return true;}
        FString raw=key.GetFName().ToString();
        if(raw.Len()==1&&o.input(char(raw[0])))return true;
        static const FKey digits[]={EKeys::Zero,EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five,EKeys::Six,EKeys::Seven,EKeys::Eight,EKeys::Nine,
            EKeys::NumPadZero,EKeys::NumPadOne,EKeys::NumPadTwo,EKeys::NumPadThree,EKeys::NumPadFour,EKeys::NumPadFive,EKeys::NumPadSix,EKeys::NumPadSeven,EKeys::NumPadEight,EKeys::NumPadNine};
        for(int i=0;i<20;i++)if(key==digits[i]){o.input(char('0'+i%10));return true;}
        model.notice="Эта клавиша зарезервирована";return true;
    }
    if(model.page==Page::Map&&key==EKeys::SpaceBar){run(Action::Focus);return true;}
    if(model.page==Page::Settings&&key==EKeys::Tab){o.switchTab(o.tab+(ev.IsShiftDown()?-1:1));return true;}
    int n=int(view.hits.size());
    if(n==0)return true;
    model.selected=std::clamp(model.selected,0,n-1);
    if(key==EKeys::Up||key==EKeys::Left||key==EKeys::Down||key==EKeys::Right){
        model.pointer={-1,-1};int delta=key==EKeys::Up||key==EKeys::Left?-1:1;
        model.selected=(model.selected+n+delta)%n;return true;
    }
    if(key==EKeys::PageDown||key==EKeys::PageUp){o.scroll(key==EKeys::PageDown?8:-8);return true;}
    if(key==EKeys::Enter&&!ev.IsRepeat()){
        auto h=view.hits[model.selected];run(h.a,h.id);
    }
    return true;
}


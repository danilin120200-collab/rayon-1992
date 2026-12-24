#pragma once
#include "nav17.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdlib>
#include <string>
#include <vector>

// Portable model. All coordinates here are in design units (1600 x 900)
// except for player, goal, centre and POIs, which use UE centimetres.
namespace r17 {
using Str = std::string;
struct Rect {
    double x,y,w,h;
    bool has(Point p) const {return x<=p.x && p.x<x+w && y<=p.y && p.y<y+h;}
};
constexpr Rect chart{65,174,1138,574};
constexpr Point origin{634,461};
struct Chart {
    Point centre{5400,1780},anchor{},grab{},last{};
    double z=1,aim=1;
    bool held=false,pan=false;
    double factor() const {return z*.024;}
    Point project(Point p) const {return {origin.x+(p.x-centre.x)*factor(),origin.y+(p.y-centre.y)*factor()};}
    Point inverse(Point p) const {return {centre.x+(p.x-origin.x)/factor(),centre.y+(p.y-origin.y)/factor()};}
    void limit(){
        centre.x=std::clamp(centre.x,-15900.,27500.);
        centre.y=std::clamp(centre.y,-4900.,8500.);
    }
    void zoom(Point p,double steps){
        if(!chart.has(p)||held) return;
        anchor=p; aim=std::clamp(aim*std::pow(1.3,steps),1.,12.);
    }
    void tick(double dt){
        if(aim==z) return;
        auto at=inverse(anchor);
        z=aim+(z-aim)*std::exp(-14*std::max(0.,dt));
        if(std::abs(z-aim)<.0001) z=aim;
        auto b=inverse(anchor);
        centre.x+=at.x-b.x; centre.y+=at.y-b.y; limit();
    }
    void down(Point p){if(chart.has(p)){grab=last=p; held=true; pan=false; aim=z;}}
    void move(Point p){
        if(!held) return;
        if(!pan && distance(grab,p)<5) return;
        pan=true;
        centre.x-=(p.x-last.x)/factor(); centre.y-=(p.y-last.y)/factor();
        last=p; limit();
    }
    bool up(Point p){move(p); bool click=held&&!pan&&chart.has(p); held=pan=false; return click;}
    void focus(Point p){centre=p;limit();z=aim=std::max(z,2.);held=pan=false;}
};
enum Setting {
    Resolution, Mode, Sync, GameFPS, MenuFPS, PauseFPS, SleepFPS, ResolutionScale, Bright, Gamma,
    Quality, Texture, Shadow, Lighting, Reflection, Plants, ViewDistance, Actors, Hair, Cars, Effects, Post, AA, AF, Blur, AO,
    Volume, Music, Radio, Speech, Fx, Ambient, Mouse, Invert, Drive, BindFirst,
    BindLast=BindFirst+9, ShowFPS, Mini, Subs, Scale, Total
};
struct Item {const char* id; const char* text; int lo,hi,initial,step=1;};
constexpr char keys[]="ECJVRFGHMZ";
constexpr char allowed[]="BCEFGHIJKLMNPQRTUVXZ";
constexpr Item items[]={
    {"Resolution","Разрешение",0,255,0},{"Mode","Режим экрана",0,2,1},{"Sync","Вертикальная синхронизация",0,1,0},
    {"GameFPS","Частота кадров в игре",0,300,0},{"MenuFPS","Главное меню",0,300,60},
    {"PauseFPS","На паузе",0,300,60},{"SleepFPS","В фоне",0,300,15},
    {"ResolutionScale","Масштаб рендеринга",50,150,100,5},{"Bright","Яркость",50,150,100,5},{"Gamma","Гамма",160,280,220,5},
    {"Quality","Качество графики",0,4,2},{"Texture","Текстуры",0,3,2},{"Shadow","Тени",0,3,2},
    {"Lighting","Освещение",0,3,2},{"Reflection","Отражения",0,3,2},{"Plants","Растительность",0,3,2},
    {"View","Дальность прорисовки",0,3,2},{"Actors","Персонажи",0,3,2},{"Hair","Волосы",0,3,2},
    {"Cars","Автомобили",0,3,2},{"Effects","Эффекты",0,3,2},{"Post","Постобработка",0,3,2},
    {"AA","Сглаживание",0,3,2},{"AF","Анизотропная фильтрация",0,4,4},
    {"Blur","Размытие в движении",0,1,0},{"AO","Контактное затенение",0,3,2},
    {"Volume","Общая громкость",0,100,100,5},{"Music","Музыка",0,100,80,5},{"Radio","Радио в машине",0,100,100,5},
    {"Speech","Речь",0,100,100,5},{"Fx","Эффекты",0,100,100,5},{"Ambient","Окружение",0,100,100,5},
    {"Mouse","Чувствительность мыши",10,300,100,5},{"Invert","Инверсия по вертикали",0,1,0},
    {"Drive","Камера в машине",10,300,100,5},
    {"KeyE","Действие",65,90,'E'},{"KeyC","Присесть",65,90,'C'},{"KeyJ","Куртка",65,90,'J'},
    {"KeyV","Камера",65,90,'V'},{"KeyR","Вернуть машину",65,90,'R'},{"KeyF","Джеб / ринг",65,90,'F'},
    {"KeyG","Удар / гудок",65,90,'G'},{"KeyH","Подсказки",65,90,'H'},{"KeyM","Карта",65,90,'M'},
    {"KeyZ","Двигатель",65,90,'Z'},{"ShowFPS","Счётчик FPS",0,1,0},{"Mini","Мини-карта",0,1,1},
    {"Subs","Субтитры",0,1,1},{"Scale","Масштаб интерфейса",80,120,100,5}
};
static_assert(sizeof(items)/sizeof(items[0])==Total,"Setting schema");
constexpr int tabs[]={0,Quality,Volume,Mouse,ShowFPS,Total};
constexpr const char* categories[]={"Экран","Графика","Звук","Управление","Интерфейс"};
constexpr const char* quality[]={"Низкие","Средние","Высокие","Ультра","Пользовательские"};
constexpr int stops[]={0,30,60,75,90,100,120,144,165,240,300};
using Profile=std::array<int,Total>;
inline Profile defaults(){Profile p{};for(int i=0;i<Total;++i)p[i]=items[i].initial;return p;}
inline bool fpsField(int i){return i>=GameFPS&&i<=SleepFPS;}
inline int cap(const Profile& p,bool front,bool paused,bool active){
    return p[!active?SleepFPS:front?MenuFPS:paused?PauseFPS:GameFPS];
}
struct Options {
    Profile saved=defaults(),draft=saved;
    std::vector<std::pair<int,int>> sizes{{1920,1080}};
    int tab=0,edit=-1,first=0;
    Str digits;
    double deadline=0;
    void validate(){
        for(int i=0;i<Total;i++)saved[i]=std::clamp(saved[i],items[i].lo,items[i].hi);
        saved[Resolution]=std::min(saved[Resolution],int(sizes.size())-1);
        Str used;
        for(int i=BindFirst;i<=BindLast;++i){
            char c=char(saved[i]);
            if(Str(allowed).find(c)==Str::npos||used.find(c)!=Str::npos){
                resetKeys(saved); break;
            }
            used+=c;
        }
        draft=saved;
    }
    static void resetKeys(Profile& p){for(int i=BindFirst;i<=BindLast;i++)p[i]=items[i].initial;}
    void switchTab(int n){tab=(n+5)%5;first=tabs[tab];edit=-1;digits.clear();}
    void scroll(int by){first=std::clamp(first+by,tabs[tab],std::max(tabs[tab],tabs[tab+1]-10));}
    void beginEdit(int i){edit=i;digits.clear();}
    bool input(char c){
        if(edit>=BindFirst&&edit<=BindLast&&Str(allowed).find(c)!=Str::npos){
            for(int j=BindFirst;j<=BindLast;++j)if(draft[j]==c){std::swap(draft[edit],draft[j]);edit=-1;return true;}
            draft[edit]=c;edit=-1;return true;
        }
        if(!fpsField(edit))return false;
        if(c=='\b'){if(!digits.empty())digits.pop_back();return true;}
        if(c=='\r'){if(!digits.empty())draft[edit]=std::atoi(digits.c_str());edit=-1;return true;}
        if(c<'0'||c>'9'||digits.size()>=3||std::atoi((digits+c).c_str())>300)return false;
        digits+=c;return true;
    }
    void set(int i,int n){
        if(i<0||i>=Total)return;
        edit=-1;
        if(i>=BindFirst&&i<=BindLast){beginEdit(i);return;}
        if(i==Resolution){
            n=std::clamp(n,0,int(sizes.size())-1);
            // Borderless always uses the desktop. Choosing a different
            // size therefore selects a resizable window for the trial.
            if(n!=draft[i]&&draft[Mode]==1)draft[Mode]=2;
        }
        if(i==Quality)n=std::clamp(n,0,3);
        draft[i]=std::clamp(n,items[i].lo,items[i].hi);
        if(i==Quality){
            for(int j=Texture;j<=AO;++j)draft[j]=draft[i];
            draft[Blur]=0;draft[AF]=std::min(n+2,4);draft[AA]=n==3?3:(n==0?1:2);
        } else if(i>=Texture&&i<=AO)draft[Quality]=4;
    }
    void change(int i,int d){
        int n=draft[i];
        if(fpsField(i)){
            if(d>0){for(int k:stops)if(k>n){n=k;break;}}
            else for(int k:stops)if(k<draft[i])n=k;
            set(i,n);
        }else set(i,n+items[i].step*d);
    }
    bool begin(double now){
        if(edit>=BindFirst)return false;
        if(fpsField(edit))input('\r');
        if(draft[Resolution]!=saved[Resolution]||draft[Mode]!=saved[Mode]){
            deadline=now+15.; return true;
        }
        return false;
    }
    bool expired(double now)const{return deadline>0&&now>=deadline;}
    void finish(bool keep){if(keep)saved=draft;else draft=saved;deadline=0;edit=-1;}
    Str value(int i) const {
        int n=draft[i];
        if(edit==i)return fpsField(i)?digits+"_":"Нажмите клавишу";
        if(i==Resolution){
            auto s=sizes[n];return std::to_string(s.first)+" × "+std::to_string(s.second);
        }
        if(i==Mode)return n==0?"Полный экран":n==1?"Без рамки":"В окне";
        if(fpsField(i))return n?std::to_string(n)+" FPS":"Без лимита";
        if(i==AA)return n==0?"Выкл.":n==1?"FXAA":n==2?"FXAA +":"TAA";
        if(i==AF)return std::to_string(1<<n)+"×";
        if(items[i].hi==1)return n?"Вкл.":"Выкл.";
        if(i>=Quality&&i<=AO)return quality[n];
        if(i>=BindFirst&&i<=BindLast)return Str(1,char(n));
        if(i==Gamma)return std::to_string(n/100)+","+std::to_string(n%100/10)+std::to_string(n%10);
        return std::to_string(n)+" %";
    }
};
enum class Page {Play,Home,Pause,Game,Load,Save,Settings,Map,Confirm,Loading};
enum class Action {None,Resume,NewGame,Game,Load,Save,Settings,Map,Home,Quit,Cancel,Apply,Reset,Accept,Reject,Focus,Clear,Back,Keys,Slot,Tab,Minus,Plus,Edit,POI};
struct Hot {Rect r;Action a;int id=0;};
struct Slot {bool valid=false,exists=false;Str time;};
struct Place {Point pos; Str title; int icon;};
struct Model {
    Options opts;
    Page page=Page::Home,previous=Page::Home;
    Action question=Action::None;
    int slot=-1,selected=0,latest=-1;
    std::array<Slot,6> slots{};
    int fadeIndex=0;
    bool inWorld=false,hasGoal=false,driving=false;
    Point player{},goal{},pointer{-1,-1};
    Chart map;
    double yaw=0,now=0,since=0,fps=0,fadeUntil=0;
    Str notice;
    std::vector<Place> places{
        {{-72,-1392},"Квартира Ивана",0},{{13200,2900},"Боксёрский зал",1},
        {{23945,4390},"АЗС",2},{{-12242,3620},"КПП завода",3},
        {{-14128,3486},"Цех",4},{{847.1,-608.37},"Продукты",5},{{-15.75,3010.7},"Гаражи",6}
    };
    std::array<double,6> hot{};
    bool hovered=false;
    void hover(int row,double dt){
        hovered=true;
        const double mix=1.-std::exp(-20.*std::max(0.,dt));
        for(int i=0;i<6;i++)hot[i]+=((row==i?1.:0.)-hot[i])*mix;
    }
    void show(Page p){hot={};hovered=false;page=p;since=now;selected=0;notice.clear();map.held=map.pan=false;opts.edit=-1;}
    void ask(Action a,int i=-1){previous=page;question=a;slot=i;show(Page::Confirm);}
    void point(Point p){
        for(const auto& place:places)if(distance(map.project(place.pos),p)<17){goal=place.pos;hasGoal=true;return;}
        goal=map.inverse(p);goal.x=std::clamp(goal.x,-15833.,27400.);goal.y=std::clamp(goal.y,-4866.,8466.);
        hasGoal=true;
    }
};
} // namespace r17

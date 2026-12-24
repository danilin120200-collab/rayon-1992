// Feed the same C++ draw commands to a platform-independent review renderer.
// No assets, saved games, performance counters or Unreal installation are mocked.
#include "RayonView.h"
#include <iostream>
#include <iomanip>

using namespace r17;

static void emit(Model& m, const Str& name, const Str& note="", double click=0) {
    struct r17::View v; v.paint(m);
    std::cout << '[' << std::quoted(name) << ',' << m.pointer.x << ',' << m.pointer.y
              << ',' << std::quoted(note) << ',' << click << ",[";
    const char* comma="";
    for(const auto& op:v.draw){
        std::cout << comma << '[' << int(op.kind) << ',' << op.r.x << ',' << op.r.y << ','
                  << op.r.w << ',' << op.r.h << ',' << op.color << ',' << op.alpha << ','
                  << op.size << ',' << std::quoted(op.text) << ',' << op.weight << ']';
        comma=",";
    }
    std::cout << "]]\n";
}

static Point mix(Point a, Point b, double t) {
    t=std::clamp(t,0.,1.); t=t*t*(3-2*t);
    return {a.x+(b.x-a.x)*t, a.y+(b.y-a.y)*t};
}

static Model atlas() {
    Model m; m.inWorld=true; m.show(Page::Map);
    // West road from the project's RayonWay134 test. Only positions verified
    // in the Block16 graph and recorded actor transforms are shown.
    m.player={-6100,3620}; m.yaw=90;
    if(std::none_of(m.places.begin(),m.places.end(),[](const Place& p){return p.icon==6;}))
        m.places.push_back({{-15.75,3010.7},"Гаражи",6});
    return m;
}

static void frames() {
    Model m=atlas();
    const Point gym{13200,2900};
    const auto start=m.map.project(m.player);
    auto dest=m.map.project(gym);
    const Point anchor{584,472}, hand{940,516}, drop{390,549}, reset{620,470};
    Point second{}, third{};
    for(int i=0;i<300;++i) {
        Str note; double click=0;
        m.now=i/30.;
        if(i<34) m.pointer=mix(start,dest,i/29.);
        if(i==32) m.map.down(m.pointer);
        if(i==36 && m.map.up(m.pointer))m.point(m.pointer);
        if(i>=32 && i<50){note="ЛКМ    •    Поставить точку";click=(i-32)/18.;}
        if(i>=50 && i<72)m.pointer=mix(dest,anchor,(i-50)/19.);
        if(i==72 || i==80 || i==88 || i==96)m.map.zoom(m.pointer,1);
        if(i>=72 && i<112)note="Колесо    •    Приблизить";
        if(i>=112 && i<134)m.pointer=mix(anchor,hand,(i-112)/19.);
        if(i==134)m.map.down(m.pointer);
        if(i>=134 && i<=170) {
            note="Удержание ЛКМ    •    Переместить карту";
            m.pointer=mix(hand,drop,(i-134)/36.);
            m.map.move(m.pointer);
        }
        if(i==171){if(m.map.up(m.pointer))std::abort();second=m.map.project(gym);}
        if(i>=171 && i<192)m.pointer=mix(drop,second,(i-171)/18.);
        if(i==192){m.hasGoal=false;third=m.map.project({15200,1120});}
        if(i>=192&&i<210){click=(i-192)/18.;note="ПКМ    •    Убрать точку";}
        if(i>=210 && i<232)m.pointer=mix(second,third,(i-210)/18.);
        if(i==232)m.map.down(m.pointer);
        if(i==236 && m.map.up(m.pointer))m.point(m.pointer);
        if(i>=232 && i<245){note="ЛКМ    •    Поставить точку";click=(i-232)/13.;}
        if(i>=245 && i<262)m.pointer=mix(third,reset,(i-245)/15.);
        if(i==262 || i==267 || i==272 || i==277)m.map.zoom(m.pointer,-1);
        if(i>=262 && i<290)note="Колесо    •    Отдалить";
        if(i>=289)m.pointer=mix(reset,{860,686},(i-289)/10.);
        m.map.tick(1./30.);
        if((i==42 && distance(m.goal,gym)>1e-6) || (i==180 && !m.hasGoal)
            || (i==198 && m.hasGoal) || (i==240 && !m.hasGoal)) std::abort();
        emit(m,"frame",note,click);
    }
}

static void screens() {
    Model m; m.now=1; emit(m,"01_home");
    m.inWorld=true; m.show(Page::Pause); m.selected=2; m.now+=1; emit(m,"02_pause");
    m.show(Page::Game); emit(m,"03_game");
    m.show(Page::Save); emit(m,"04_save");
    m.inWorld=false; m.show(Page::Load); emit(m,"05_load");
    m.show(Page::Settings);
    const Str names[]={"06_display","07_graphics","09_sound","10_controls","12_interface"};
    for(int tab=0;tab<5;++tab){
        m.opts.switchTab(tab); m.selected=tab;
        emit(m,names[tab]);
        if(tab==1 || tab==3){m.opts.scroll(10); emit(m,tab==1?"08_graphics_more":"11_controls_more");}
    }
    m.opts.switchTab(0); m.opts.set(Mode,2); m.opts.begin(m.now);
    m.ask(Action::Apply); emit(m,"13_display_confirm");
    m.opts.finish(false);
    m.ask(Action::NewGame);emit(m,"14_new_game");
    m.inWorld=true;
    m.ask(Action::Home); emit(m,"15_return_home");
    m.ask(Action::Quit); emit(m,"16_exit");
    m.ask(Action::Save,1); emit(m,"17_save_confirm");
    m.show(Page::Loading);
    for(int i=0;i<3;i++){m.now=m.since+1.5+4.3*i;emit(m,"18_loading_"+std::to_string(i+1));}
    auto a=atlas();a.point(a.map.project({13200,2900}));emit(a,"19_map");
    a.map.zoom({584,472},3); for(int i=0;i<45;++i)a.map.tick(1./30.);
    emit(a,"20_map_zoom");
}

int main(int argc,char** argv){
    std::cout << std::setprecision(10);
    if(argc==2 && Str(argv[1])=="movie")frames();
    else screens();
}

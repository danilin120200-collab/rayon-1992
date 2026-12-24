#pragma once
#include "RayonModel.h"

// A single draw list and hit list for UE Slate and the off-device review renderer.
namespace r17 {
constexpr unsigned milk=0xfff4df,gold=0xffbf67,light=0xbdc7bc,dim=0x94a29d,ink=0x071214,
    deep=0x111f20,paper=0xe6e1d3,pine=0x143635,cyan=0x66e0d1;
enum class Kind {Fill,Text,Line,Image,Clip,EndClip};
struct Op {
    Kind kind; Rect r; unsigned color=milk; double alpha=1,size=0; Str text{};
    int weight=0;
};
struct View {
    std::vector<Op> draw;
    std::vector<Hot> hits;
    void box(double x,double y,double w,double h,unsigned c,double a=1){draw.push_back({Kind::Fill,{x,y,w,h},c,a});}
    void txt(double x,double y,Str t,double size=24,unsigned c=milk,int w=0,double a=1){
        draw.push_back({Kind::Text,{x,y,0,0},c,a,size,t,w});
    }
    void line(double x,double y,double a,double b,unsigned c,double width=2,double alpha=1){
        draw.push_back({Kind::Line,{x,y,a,b},c,alpha,width});
    }
    void image(int idx,double a=1){draw.push_back({Kind::Image,{0,0,1600,900},0xffffff,a,0,"",idx});}
    bool hit(const Model&m,Rect r,Action act,int id=0){
        hits.push_back({r,act,id});
        return (m.pointer.x>=0?r.has(m.pointer):m.selected==int(hits.size())-1);
    }
    void button(const Model&m,Rect r,Str t,Action act,int id=0,bool primary=false){
        bool over=hit(m,r,act,id);
        box(r.x,r.y,r.w,r.h,over?milk:primary?gold:0x263839,over||primary?1:.94);
        txt(r.x+22,r.y+(r.h-26)*.5,t,21,over||primary?ink:milk,1);
    }
    void shade(double base=.0){
        box(0,0,1600,900,ink,base);
        for(int i=0;i<100;i++)box(i*11,0,11.1,900,0x030d10,.88*std::pow(1-i*.01,1.42));
        for(int i=0;i<30;i++)box(0,900-8*(i+1),1600,8.1,ink,.68*std::pow(1.-i/30.,1.4));
    }
    void title(Str name){
        txt(78,56,"РАЙОН   /   1992",18,gold,1);
        txt(76,88,name,47,milk,1);
    }
    void menu(const Model&m){
        const bool paused=m.inWorld;
        image(paused?1:0);shade(paused?.22:.06);
        double t=std::min(1.,std::max(0.,(m.now-m.since)*4));
        txt(100,105,paused?"П А У З А":"П О С Л Е   Д О Ж Д Я",18,gold,1);
        txt(93,143,"РАЙОН",108,milk,1);
        box(101,287,194,3,gold);txt(320,255,"1992",49,gold,1);
        auto row=[&](int i,Str s,Action a,bool enabled=true){
            double y=371+i*61;
            bool over=enabled&&hit(m,{87,y,435,56},a);
            double f=std::clamp(t*1.6-.09*i,0.,1.);
            double u=enabled&&m.hovered?m.hot[hits.size()-1]:(over?1.:0.);
            if(u>.005){
                box(90,y,419,56,ink,.62*u);
                box(90,y,4,56,gold,u);
                line(113,y+28,113+19*u,y+28,gold,2.4,u);
            }
            txt((107+44*u)-16*(1-f),y+9,s,29,over?gold:milk,1,(enabled?1:.34)*f);
        };
        row(0,"Продолжить",Action::Resume,paused||m.latest>=0);
        if(!paused){
            row(1,"Новая игра",Action::NewGame);
            row(2,"Загрузить игру",Action::Load,m.latest>=0);
            row(3,"Настройки",Action::Settings);
            row(4,"Выход",Action::Quit);
        }else{
            row(1,"Игра",Action::Game);row(2,"Карта",Action::Map);
            row(3,"Настройки",Action::Settings);row(4,"Выход в главное меню",Action::Home);
            row(5,"Выход из игры",Action::Quit);
        }
        txt(103,812,"МОСКВА   •   ОСЕНЬ 1992",17,light,1);
        txt(1396,812,"0.17 S",17,light,1);
        if(!m.notice.empty())txt(580,811,m.notice,20,gold);
    }
    void loading(double elapsed){
        int n=int(elapsed/4.3)%3;
        double f=std::min(1.,std::fmod(elapsed,4.3)/.45);
        if(elapsed>=4.3)image((n+2)%3);
        image(n,f);
        shade(.04);
        txt(88,78,"РАЙОН",53,milk,1);txt(317,91,"1992",36,gold,1);
        const char* hints[]={"Подойдите к двери, чтобы увидеть подсказку действия","На карте поставьте точку левой кнопкой мыши","Перед тренировкой переоденьтесь в раздевалке"};
        txt(88,764,"ПОДСКАЗКА",17,gold,1);txt(88,803,hints[n],24,milk,1);
        txt(1331,763,"Загрузка",23,milk,1);
        box(1331,815,174,3,milk,.27);box(1331+118*(.5-.5*std::cos(elapsed*3.86)),815,56,3,gold);
    }
    void settings(const Model&m){
        const auto&o=m.opts;
        title("Настройки");
        for(int i=0;i<5;i++){
            double x=81+i*283;
            bool active=o.tab==i,over=hit(m,{x,161,266,52},Action::Tab,i);
            txt(x+6,172,categories[i],24,active||over?gold:light,1);
            box(x,209,264,active?3:1,active?gold:light,active?1:.22);
        }
        int end=std::min(o.first+10,tabs[o.tab+1]);
        for(int i=o.first;i<end;i++){
            double y=229+48*(i-o.first);
            bool pointed=Rect{81,y,1400,46}.has(m.pointer);
            if(pointed||o.edit==i)box(80,y,1397,46,0x3a4945,.64);
            else if((i-o.first)%2==0)box(80,y,1397,46,0x22302f,.63);
            txt(100,y+9,items[i].text,23,milk);
            if(o.saved[i]!=o.draft[i])box(81,y,4,46,gold);
            bool key=i>=BindFirst&&i<=BindLast;
            if(!key){
                bool l=hit(m,{906,y,58,46},Action::Minus,i);
                bool r=hit(m,{1390,y,64,46},Action::Plus,i);
                txt(925,y+2,"‹",32,l?milk:gold,1);txt(1411,y+2,"›",32,r?milk:gold,1);
            }
            bool over=hit(m,{965,y,420,46},Action::Edit,i);
            txt(1018,y+9,o.value(i),22,(over||o.edit==i)?gold:milk,1);
        }
        int count=tabs[o.tab+1]-tabs[o.tab];
        if(count>10){
            box(1498,230,4,480,light,.17);
            box(1498,230+480.*(o.first-tabs[o.tab])/count,4,4800./count,gold);
        }
        if(o.tab==3)button(m,{1126,720,355,44},"Сбросить управление",Action::Keys);
        Str help=o.tab==0?"Лимит FPS от 0 до 300. Нажмите на число для ввода. 0 снимает лимит.":
            o.tab==3?"Выберите действие и нажмите клавишу. Esc отменяет ввод.":
            count>10?"Прокрутите список колёсиком мыши.":"Изменения вступят в силу после применения.";
        if(o.tab==0&&o.draft[Sync])help="VSync может ограничить частоту кадров частотой монитора.";
        txt(86,728,m.notice.empty()?help:m.notice,19,light);
        button(m,{83,789,249,58},"Применить",Action::Apply,0,true);
        button(m,{345,789,214,58},"Отменить",Action::Cancel);
        button(m,{573,789,269,58},"По умолчанию",Action::Reset);
        txt(1260,807,"Esc    Назад",19,light);
    }
    void icon(int kind,double x,double y,double k,unsigned c){
        auto path=[&](std::initializer_list<Point> a){
            auto p=*a.begin();for(auto it=a.begin()+1;it!=a.end();++it){line(x+k*p.x,y+k*p.y,x+k*it->x,y+k*it->y,c,k*2);p=*it;}
        };
        switch(kind){
            case 0:path({{-10,0},{0,-9},{10,0}});path({{-7,-2},{-7,8},{7,8},{7,-2}});path({{0,8},{0,1}});break;
            case 1:path({{-8,4},{-10,-3},{-7,-9},{2,-9},{5,-5},{9,-5},{8,1},{5,4},{5,9},{-6,9},{-6,4},{5,4}});break;
            case 2:path({{-9,8},{3,8},{3,-9},{-8,-9},{-8,8}});path({{-8,-2},{3,-2},{6,0},{6,5},{9,5},{9,-5},{6,-8}});break;
            case 3:path({{-10,8},{-10,-3},{-3,1},{-3,-3},{4,1},{5,-9},{9,-9},{10,8},{-10,8}});break;
            case 4:path({{-9,9},{4,-4},{3,-8},{7,-10},{6,-6},{10,-7},{8,-3},{4,-3}});path({{-8,-8},{8,8}});break;
            case 5:path({{-9,-3},{9,-3},{7,9},{-7,9},{-9,-3}});path({{-4,-2},{-4,-7},{0,-10},{4,-7},{4,-2}});break;
            case 6:path({{-9,9},{-9,-6},{0,-9},{9,-6},{9,9}});path({{-5,7},{-5,-2},{5,-2},{5,7}});break;
            default:path({{-7,7},{-7,-9},{7,-9},{7,7},{-7,7}});path({{-7,0},{7,0}});path({{-5,7},{-5,10}});path({{5,7},{5,10}});
        }
    }
    void atlas(const Model&m){
        const Chart& a=m.map;
        title("Карта района");
        button(m,{1240,82,288,55},"К персонажу",Action::Focus);
        draw.push_back({Kind::Clip,chart});
        box(chart.x,chart.y,chart.w,chart.h,0x243633);
        auto nw=a.project({-19200,-6400});
        draw.push_back({Kind::Image,{nw.x,nw.y,51200*a.factor(),16000*a.factor()},0xffffff,1,0,"",3});
        for(auto pair:roads()){
            auto p=a.project(pair.first),q=a.project(pair.second);
            line(p.x,p.y,q.x,q.y,0xaab5a3,std::min(24.,a.z*3.6),.5);
        }
        auto path=m.hasGoal?route(m.player,m.goal):std::vector<Point>{};
        for(int pass=0;pass<2;pass++)for(size_t i=1;i<path.size();i++){
            auto p=a.project(path[i-1]),q=a.project(path[i]);
            line(p.x,p.y,q.x,q.y,pass?gold:ink,pass?5:9);
        }
        std::vector<Point> shown;
        for(auto& place:m.places){
            auto p=a.project(place.pos);
            if(!chart.has(p))continue;
            bool near=false;
            for(auto q:shown)if(distance(p,q)<32)near=true;
            if(near)continue;
            shown.push_back(p);
            double k=std::min(1.38,.9+a.z*.08);
            box(p.x-16*k,p.y-16*k,32*k,32*k,paper);
            icon(place.icon,p.x,p.y,k,pine);
            if((a.z>=2.6||distance(p,m.pointer)<23)&&p.x<chart.x+chart.w-186){
                double w=22+place.title.size()*5.6;
                box(p.x+18*k,p.y-15,w,31,ink,.91);txt(p.x+24*k,p.y-12,place.title,18,milk,1);
            }
        }
        if(m.hasGoal){
            auto p=a.project(m.goal);
            for(double d:{-1.,1.}){line(p.x-11,p.y,p.x,p.y+d*13,gold,4);line(p.x+11,p.y,p.x,p.y+d*13,gold,4);}
        }
        auto here=a.project(m.player);
        auto arrow=[&](double angle,double radius){
            auto r=(m.yaw+angle)*.017453292519943295;
            return Point{here.x+radius*std::sin(r),here.y-radius*std::cos(r)};
        };
        for(double sign:{-1.,1.}){
            auto nose=arrow(0,17),fin=arrow(142*sign,14);
            line(nose.x,nose.y,fin.x,fin.y,ink,10);line(nose.x,nose.y,fin.x,fin.y,cyan,5);
            line(fin.x,fin.y,here.x,here.y,cyan,4);
        }
        draw.push_back({Kind::EndClip,chart});
        txt(1240,179,"ОБОЗНАЧЕНИЯ",17,gold,1);
        int row=0;std::array<bool,8> used{};
        for(int i=0;i<int(m.places.size());i++){
            auto &o=m.places[i];if(used[o.icon])continue;used[o.icon]=true;
            double y=222+47*row++;
            bool over=hit(m,{1237,y-4,295,44},Action::POI,i);
            icon(o.icon,1256,y+14,1.03,over?gold:milk);txt(1286,y+1,o.title,21,over?gold:milk);
        }
        txt(1240,616,"МАРШРУТ",16,gold,1);
        if(m.hasGoal)txt(1240,644,std::to_string(int(std::round(length(path)/100)))+" м",34,milk,1);
        else txt(1240,649,"Выберите точку",22,light);
        if(m.hasGoal)button(m,{1240,701,283,48},"Убрать точку",Action::Clear);
        txt(85,780,"ЛКМ    Маршрут      ПКМ    Убрать      Колесо    Масштаб      Зажмите ЛКМ для перемещения",20,light);
        button(m,{1240,782,283,56},"Назад",Action::Back);
    }
    void slots(const Model&m){
        bool save=m.page==Page::Save;
        title(save?"Сохранить игру":"Загрузить игру");
        for(int i=save?1:0;i<6;i++){
            double y=190+i*88;
            bool over=(save||m.slots[i].valid)&&hit(m,{82,y,1400,76},Action::Slot,i);
            box(82,y,1400,76,over?0x31413c:deep,.92);
            if(over)box(82,y,5,76,gold);
            txt(113,y+19,i?"Сохранение "+std::to_string(i):"Автосохранение",26,over?gold:milk,1);
            txt(864,y+23,m.slots[i].valid?m.slots[i].time:m.slots[i].exists?"Недоступно":"Свободно",21,light);
        }
        button(m,{82,777,220,58},"Назад",Action::Back);
        txt(338,793,m.notice,21,gold);
    }
    void dialog(const Model&m){
        bool video=m.opts.deadline>0;
        Str s=video?"Сохранить режим экрана?":m.question==Action::Home?"Вернуться в главное меню?":
            m.question==Action::NewGame?"Начать новую игру?":m.question==Action::Save?"Записать в ячейку "+std::to_string(m.slot)+"?":"Выйти из игры?";
        box(305,275,990,350,deep);box(305,275,990,4,gold);
        txt(365,342,s,38,milk,1);
        txt(365,411,video?"Возврат к прежним параметрам через "+std::to_string(std::max(0,int(std::ceil(m.opts.deadline-m.now))))+" с":
            m.question==Action::Save?(m.slots[m.slot].exists?"Предыдущая запись будет заменена.":"Эта ячейка свободна."):
            m.inWorld?"Несохранённые изменения будут потеряны.":"Ручные сохранения останутся доступны.",22,light);
        button(m,{365,505,260,59},"Отмена",Action::Reject);
        button(m,{648,505,310,59},video?"Сохранить":"Подтвердить",Action::Accept,0,true);
    }
    void paint(const Model&m){
        draw.clear();hits.clear();
        if(m.page==Page::Play){
            if(m.fadeUntil>m.now){
                image(m.fadeIndex,std::min(1.,(m.fadeUntil-m.now)/.25));
            }
            if(m.opts.saved[ShowFPS]){box(1447,22,141,42,ink,.78);txt(1460,30,std::to_string(int(m.fps+.5))+" FPS",21,milk,1);}return;}
        if(m.page==Page::Loading){loading(m.now-m.since);return;}
        if(m.page==Page::Home||m.page==Page::Pause){menu(m);return;}
        image(m.inWorld?1:0);box(0,0,1600,900,ink,.922);
        switch(m.page){
            case Page::Map:atlas(m);break;
            case Page::Settings:settings(m);break;
            case Page::Confirm:dialog(m);break;
            case Page::Game:
                title("Игра");
                button(m,{83,285,432,66},"Сохранить игру",Action::Save);
                button(m,{83,367,432,66},"Загрузить игру",Action::Load);
                button(m,{83,671,215,58},"Назад",Action::Back);
                txt(85,497,"Пять ручных сохранений и одна автоматическая запись.",22,light);break;
            default:slots(m);break;
        }
    }
};
} // namespace r17

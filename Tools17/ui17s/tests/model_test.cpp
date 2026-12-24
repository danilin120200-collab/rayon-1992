#include "RayonView.h"
#include <cassert>
#include <set>
#include <iostream>

using namespace r17;
static Hot click(View& v,Point p) {
    Hot result{{0,0,0,0},Action::None};
    for(auto h:v.hits) if(h.r.has(p)){assert(result.a==Action::None);result=h;}
    return result;
}
int main(){
    Model m; View v;
    auto& o=m.opts;
    m.hover(1,.03);assert(m.hot[1]>0&&m.hot[1]<1);m.show(Page::Home);
    o.sizes={{1280,720},{1600,900},{1920,1080}};
    for(int id=GameFPS;id<=SleepFPS;id++)for(int n=0;n<=300;n++){
        o.beginEdit(id);for(char c:std::to_string(n))assert(o.input(c));
        assert(o.input('\r'));assert(o.draft[id]==n);
        auto tmp=o;o.change(id,1);assert(o.draft[id]>=n&&o.draft[id]<=300);
        tmp.change(id,-1);assert(tmp.draft[id]<=n&&tmp.draft[id]>=0);
    }
    o.beginEdit(GameFPS);assert(o.input('3'));assert(o.input('0'));assert(!o.input('1'));
    assert(!o.input('-'));assert(o.input('\b'));assert(o.input('0'));assert(o.input('0'));assert(o.input('\r'));
    assert(o.draft[GameFPS]==300);o.finish(false);
    assert(cap(o.saved,1,0,1)==60&&cap(o.saved,0,1,1)==60&&cap(o.saved,1,0,0)==15&&cap(o.saved,0,0,1)==0);
    o.set(GameFPS,137);o.set(Mode,2);o.set(Resolution,1);
    assert(o.begin(54.25)&&o.deadline==69.25);assert(o.saved[GameFPS]==0);assert(!o.expired(69.249)&&o.expired(69.25));
    o.finish(false);assert(o.draft==o.saved&&o.saved[Mode]==1);
    o.set(Resolution,1);assert(o.begin(1));o.finish(true);assert(o.saved[Resolution]==1);
    for(int i=0;i<4;i++){o.set(Quality,i);assert(o.draft[Quality]==i);assert(o.draft[Shadow]==i&&o.draft[Cars]==i);}
    o.change(Shadow,-1);assert(o.draft[Quality]==4);
    o.beginEdit(BindFirst);assert(!o.input('W'));assert(o.input('C'));assert(o.draft[BindFirst+1]=='E');
    Options::resetKeys(o.draft);assert(o.draft[BindFirst]=='E');
    o.saved[BindFirst]='O';o.saved[AF]=100;o.validate();assert(o.saved[BindFirst]=='E'&&o.saved[AF]==4);
    m.now=1;v.paint(m);assert(click(v,{211,400}).a==Action::None);
    assert(click(v,{211,461}).a==Action::NewGame&&click(v,{240,578}).a==Action::Settings);
    m.latest=3;v.paint(m);assert(click(v,{211,400}).a==Action::Resume);
    m.inWorld=true;m.show(Page::Pause);m.now+=.5;v.paint(m);
    assert(v.draw.at(0).weight==1);
    assert(click(v,{238,519}).a==Action::Map&&click(v,{224,702}).a==Action::Quit);
    m.show(Page::Save);v.paint(m);assert(v.hits.size()==6);for(auto h:v.hits)assert(h.a!=Action::Slot||h.id!=0);
    m.show(Page::Load);v.paint(m);assert(v.hits.size()==1);
    m.show(Page::Settings);
    std::set<int> ids;
    for(int t=0;t<5;t++){
        o.switchTab(t);
        for(int pass=0;pass<2;pass++){
            v.paint(m);for(auto h:v.hits){
                assert(click(v,{h.r.x+h.r.w/2,h.r.y+h.r.h/2}).a==h.a);
                if(h.a==Action::Edit)ids.insert(h.id);
            }
            o.scroll(10);
        }
    }
    assert(ids.size()==Total);
    auto& a=m.map;Point cursor{712,430};auto pin=a.inverse(cursor);
    a.zoom(cursor,3);
    for(int i=0;i<90;i++){a.tick(1./60.);assert(distance(pin,a.inverse(cursor))<1e-6);}
    assert(a.z>2);a.down(cursor);a.move({743,472});assert(!a.up({743,472}));
    a.down(cursor);assert(a.up({714,431}));assert(!a.up(cursor));
    a.focus({0,-1400});assert(distance(a.project({0,-1400}),origin)<1e-9);
    a.zoom(cursor,100);for(int i=0;i<120;i++)a.tick(.016);assert(a.z<=12);
    m.show(Page::Map);m.map=Chart{};m.point(a.project(m.places[1].pos));assert(m.goal.x==13200&&m.hasGoal);
    for(int i=0;i<9;i++){
        v.draw.clear();v.loading(i*4.3+.68);int last=-1;
        for(auto& d:v.draw)if(d.kind==Kind::Image)last=d.weight;
        assert(last==i%3);
    }
    std::cout<<"OK: 1204 FPS inputs, "<<ids.size()<<" settings, display, keys, slots, hit regions, map and loading\n";
}

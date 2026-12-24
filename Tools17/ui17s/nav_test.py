"""Evaluate the actual generated DrawHUD expressions against native C++ routes."""
import math
import operator
import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest

if __package__:
    from . import nav
else:
    import nav


HERE = pathlib.Path(__file__).resolve().parent
HUD = HERE.parents[1] / 'Rayon1992' / 'SourceArt' / 'Block16.dsl'


def parse(text):
    """The small arithmetic, branch and print-free subset used by this graph."""
    stack = [[]]
    for token in re.findall(r'[()]|[^()\s]+', text):
        if token == '(':
            stack.append([])
        elif token == ')':
            term = stack.pop()
            stack[-1].append(tuple(term) if isinstance(term[0], float) else term)
        elif re.fullmatch(r'-?\d+\.?\d*', token):
            stack[-1].append(float(token))
        else:
            stack[-1].append(token.strip('`').replace('KismetMathLibrary.', ''))
    if len(stack) != 1:
        raise ValueError('incomplete route')
    return stack[0]


def interpolate(a,b,t):
    return tuple(i+(j-i)*t for i,j in zip(a,b))


def project(p,a,b):
    t = sum((x-i)*(j-i) for x,i,j in zip(p,a,b)) / sum((j-i)**2 for i,j in zip(a,b))
    return interpolate(a,b,min(1,max(0,t)))


def select(a,b,test):
    return a if test else b


OPS = {'FMin': min, 'FMax': max, 'FClamp': lambda x,a,b: min(b,max(x,a)),
       'Vector_Distance': math.dist, 'FindClosestPointOnSegment': project,
       'BreakVector': tuple, 'Abs': abs, 'SelectVector': select, 'SelectFloat': select,
       '+': operator.add, '-': operator.sub, '*': operator.mul, '/': operator.truediv,
       '<': operator.lt, '>': operator.gt, '<=': operator.le, '>=': operator.ge,
       'and': lambda *xs: all(xs), 'Lerp': lambda a,b,t: a+(b-a)*t}


def run(code,a,b,bounds=(-50000,50000,-50000,50000)):
    """Run the same graph with a different viewport. Coordinates remain in cm."""
    lines = []
    state = dict(pathFrom=(*a,0),pathTo=(*b,0),mapEast=a[0],southHere=a[1],
                 wayDistance=math.dist(a,b),baseX=0,baseY=0,chartScale=1,unit=1,
                 minX=bounds[0],maxX=bounds[1],minY=bounds[2],maxY=bounds[3])
    state.update({'self.WayEast':b[0],'self.WaySouth':b[1]})

    def evaluate(term):
        if isinstance(term, str):
            return state[term]
        if not isinstance(term, list):
            return term
        op = term[0]
        if op in ('bind','set'):
            name, value = term[1], evaluate(term[2])
            if isinstance(name,list):
                state.update(zip(name,value))
            else:
                state[name]=value
        elif op == 'if':
            condition=evaluate(term[1])
            for action in term[2:]:
                if action[0]=='else':
                    if not condition:
                        for item in action[1:]:
                            evaluate(item)
                elif condition:
                    evaluate(action)
        elif op == 'self.DrawLine':
            x,y,u,v = map(evaluate,term[1:5])
            lines.append(((x,y),(u,v)))
        elif op.startswith('self.'):
            return state[op]
        else:
            return OPS[op](*map(evaluate,term[1:]))
    for cmd in code:
        evaluate(cmd)
    return state['route17sCM'], lines


def native(cases):
    compiler = shutil.which('c++') or shutil.which('g++') or shutil.which('clang++')
    if not compiler:
        raise unittest.SkipTest('C++17 compiler unavailable')
    source = r'''
#include "nav17.h"
#include <iostream>
#include <iomanip>
int main() {
    r17::Point a,b;
    std::cout << std::setprecision(16);
    for(const auto& e:r17::roads())
        std::cout << e.first.x << ' ' << e.first.y << ' ' << e.second.x << ' ' << e.second.y << '\n';
    while(std::cin >> a.x >> a.y >> b.x >> b.y) {
        const auto points=r17::route(a,b);
        if(points.empty() || r17::distance(a,points.front())>1e-6 ||
           r17::distance(b,points.back())>1e-6) return 1;
        std::cout << r17::length(points);
        for (auto p:points) std::cout << ' ' << p.x << ' ' << p.y;
        std::cout << '\n';
    }
}'''
    with tempfile.TemporaryDirectory() as work:
        exe = pathlib.Path(work) / 'nav_test.exe'
        subprocess.run([compiler,'-std=c++17','-Wall','-Wextra','-Werror','-pedantic',
                        '-I',str(HERE),'-x','c++','-','-o',str(exe)],
                       input=source,text=True,check=True)
        result = subprocess.run([str(exe)],input=''.join(f'{a} {b} {c} {d}\n'
                              for (a,b),(c,d) in cases),text=True,capture_output=True,check=True)
    data=result.stdout.splitlines()
    results=[]
    for line in data[36:]:
        cm, *coords=map(float,line.split())
        results.append((cm,list(zip(coords[::2],coords[1::2]))))
    return [tuple(map(float,x.split())) for x in data[:36]], results


class Navigation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hud=HUD.read_text(encoding='utf-8')
        cls.patched=nav.patch(cls.hud)
        code=cls.patched.split('(bind route17sText')[0]
        cls.code=parse(code[code.index('(bind guideFrom '):])

    def test_graph(self):
        edges=list(nav.roads(self.hud).values())
        cases=[(interpolate(*first,0.31),interpolate(*last,0.74))
               for first in edges for last in edges]
        cases.extend([((0,-1320),(23945,4390)),((-12242,3620),(13200,2900)),
                      ((-14443,1711),(27200,3680)),((7000,1125),(7000,3680)),
                      ((0,0),(0,0)),((30,75),(50,75)),((12900,1600),(15200,1120)),
                      ((7000,1125),(7800,3680)),((7800,3680),(7000,1125)),
                      ((4300,2125),(10500,2680)),((10500,2680),(4300,2125)),
                      ((4300,3680),(10500,1125)),((4300,1125),(10500,3680))])
        graph,distances=native(cases)
        self.assertEqual(graph,[(*a,*b) for a,b in edges])
        self.assertEqual(len(distances),len(cases))
        for (start,end),(expected,points) in zip(cases,distances):
            cm,segments=run(self.code,start,end)
            # Original BP endpoint fraction clamp is 1e-5, i.e. at most
            # 0.12 cm on the longest 120 m road.
            self.assertAlmostEqual(cm,expected,delta=0.25,msg=(start,end))
            self.assertAlmostEqual(sum(math.dist(*s) for s in segments),cm,
                                   delta=1e-4,msg=(start,end))
            for a,b in zip(points,points[1:]):
                mid=interpolate(a,b,0.5)
                nearest=min(math.dist(mid,project(mid,p,q)) for p,q in segments if p!=q)
                self.assertLess(nearest,0.25,msg=(start,end,a,b))

    def test_clipping(self):
        for a,b,bounds in [((0,0),(200,300),(20,120,100,150)),
                           ((200,300),(0,0),(20,120,100,150)),
                           ((70,0),(70,210),(20,120,100,150)),
                           ((20,0),(20,210),(20,120,100,150)),
                           ((50,130),(300,130),(20,120,100,150)),
                           ((-2200,3620),(1570,3680),(-1000,1000,3300,3900))]:
            cm,lines=run(self.code,a,b,bounds)
            self.assertAlmostEqual(cm,math.dist(a,b),delta=0.25)
            visible=[line for line in lines if math.dist(*line)>1.0]
            self.assertEqual(len(visible),1)
            for x,y in visible[0]:
                self.assertAlmostEqual((x-a[0])*(b[1]-a[1]),(y-a[1])*(b[0]-a[0]),places=4)
                self.assertTrue(bounds[0]-1e-6<=x<=bounds[1]+1e-6 and
                                bounds[2]-1e-6<=y<=bounds[3]+1e-6)
        _,lines=run(self.code,(0,0),(200,300),(0,20,200,300))
        self.assertFalse(lines)

    def test_merge(self):
        self.assertEqual(nav.patch(self.patched),self.patched)
        altered=self.hud.replace('(bind FromNear1 ','(bind FromNear900 ',1)
        with self.assertRaises(ValueError):
            nav.patch(altered)
        custom=self.hud.replace('NavYard15','CustomArt').replace('0.02125','0.0382')
        result=nav.patch(custom)
        self.assertEqual(result.count('CustomArt'),custom.count('CustomArt'))
        self.assertEqual(result.count('0.0382'),custom.count('0.0382'))


if __name__ == '__main__':
    unittest.main()

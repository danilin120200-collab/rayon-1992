#pragma once
#include <cmath>
#include <cstddef>
#include <limits>
#include <utility>
#include <vector>

// Coordinates in cm. East = UE.Y and south = -UE.X. Keep segment order:
// BP_BlockHUD accepts the first matching segment at a junction.
namespace r17 {
struct Point { double x=0, y=0; };

inline std::vector<std::pair<Point,Point>> roads() {
    // Derived from nav.roads(Block16.dsl), checked by nav_test.py.
    return {
        {{0,-1320},{0,15}},
        {{0,15},{950,15}},
        {{0,15},{-1740,15}},
        {{0,15},{-15,232}},
        {{-15,232},{-398,474}},
        {{-398,474},{-528,821}},
        {{-528,821},{-528,2100}},
        {{-528,2100},{-407,2440}},
        {{-407,2440},{-8,2620}},
        {{-8,2620},{-1850,2620}},
        {{-8,2620},{1300,2620}},
        {{1300,2620},{1650,2765}},
        {{1650,2765},{1795,3150}},
        {{1795,3150},{1570,3680}},
        {{1570,3680},{-2200,3620}},
        {{-2200,3620},{-7500,3620}},
        {{-7500,3620},{-7500,1100}},
        {{-7500,3620},{-7500,5770}},
        {{-7500,3620},{-12000,3620}},
        {{-12000,3620},{-12397,3775}},
        {{-12397,3775},{-12682,3775}},
        {{-12682,3775},{-13164,3486}},
        {{-13164,3486},{-14443,3486}},
        {{-14443,3486},{-14443,1711}},
        {{1795,3150},{1940,3535}},
        {{1940,3535},{2290,3680}},
        {{2290,3680},{4300,3680}},
        {{4300,3680},{4300,1125}},
        {{4300,1125},{10500,1125}},
        {{10500,1125},{10500,3680}},
        {{10500,3680},{4300,3680}},
        {{10500,3680},{13200,3680}},
        {{13200,3680},{13200,2960}},
        {{13200,3680},{15200,3680}},
        {{15200,3680},{15200,1120}},
        {{15200,3680},{27200,3680}},
    };
}

inline double distance(Point a, Point b) {
    return std::hypot(a.x-b.x, a.y-b.y);
}

inline double length(const std::vector<Point>& points) {
    double cm=0;
    for (std::size_t i=1; i<points.size(); ++i) cm+=distance(points[i-1],points[i]);
    return cm;
}

namespace nav_detail {
using Index = std::size_t;
struct Segment { Index a, b; };
struct Anchor { Point p; Segment edge; };
constexpr double inf = std::numeric_limits<double>::infinity();

// Only the two endpoints change per query. Precompute distances and next
// hops once for the 36-junction graph. All subsequent reads are immutable.
struct Network {
    std::vector<Point> nodes;
    std::vector<Segment> edges;
    std::vector<std::vector<double>> costs;
    std::vector<std::vector<Index>> via;
    std::vector<std::vector<bool>> wraps;

    Index intern(Point p) {
        for (Index i=0; i<nodes.size(); ++i)
            if (nodes[i].x==p.x && nodes[i].y==p.y) return i;
        nodes.push_back(p);
        return nodes.size()-1;
    }

    Network() {
        for (const auto& pair: roads()) edges.push_back({intern(pair.first),intern(pair.second)});
        const Index n=nodes.size();
        costs.assign(n, std::vector<double>(n,inf));
        via.assign(n, std::vector<Index>(n,n));
        wraps.assign(n, std::vector<bool>(n,false));
        // BP longArc uses a strict half-ring comparison. On equal lengths,
        // choose the path that doesn't cross the arc's 17510 -> 0 seam.
        const auto seam=edges[30]; // segment 31 runs east to west
        wraps[seam.a][seam.b]=wraps[seam.b][seam.a]=true;
        for (Index i=0; i<n; ++i) costs[i][i]=0;
        for (auto e: edges) {
            costs[e.a][e.b]=costs[e.b][e.a]=distance(nodes[e.a],nodes[e.b]);
            via[e.a][e.b]=e.b;
            via[e.b][e.a]=e.a;
        }
        for (Index k=0; k<n; ++k)
            for (Index i=0; i<n; ++i)
                for (Index j=0; j<n; ++j) {
                    const double alt=costs[i][k]+costs[k][j];
                    if (alt<costs[i][j]) {
                        costs[i][j]=alt;
                        via[i][j]=via[i][k];
                        wraps[i][j]=wraps[i][k] || wraps[k][j];
                    }
                }
    }

    bool wrapsAt(const Anchor& anchor, Index junction) const {
        return anchor.edge.a==edges[30].a && anchor.edge.b==edges[30].b &&
               junction==edges[30].b;
    }

    Anchor snap(Point p) const {
        // Match guideFrom / guideTo. The gym has an entrance on its south side.
        if (p.x>=11700 && p.x<=14700 && p.y>=700 && p.y<=2900) p={13200,2960};
        double best=inf;
        Anchor result{};
        for (Segment e: edges) {
            const Point a=nodes[e.a], b=nodes[e.b];
            const double dx=b.x-a.x, dy=b.y-a.y;
            const double t=((p.x-a.x)*dx+(p.y-a.y)*dy)/(dx*dx+dy*dy);
            const Point h=t<=0 ? a : (t>=1 ? b : Point{a.x+dx*t,a.y+dy*t});
            const double d=distance(h,p);
            if (d<best) {
                best=d;
                result={h,e};
            }
        }
        return result;
    }
};
} // namespace nav_detail

inline std::vector<Point> route(Point start, Point end) {
    using nav_detail::Index;
    static const nav_detail::Network net;
    if (!std::isfinite(start.x) || !std::isfinite(start.y) ||
        !std::isfinite(end.x) || !std::isfinite(end.y)) return {};
    std::vector<Point> out{start};
    auto append = [&](Point p) {
        if (out.back().x!=p.x || out.back().y!=p.y) out.push_back(p);
    };
    if (distance(start,end)>=450) {
        const auto src=net.snap(start), dst=net.snap(end);
        append(src.p);
        if (src.edge.a!=dst.edge.a || src.edge.b!=dst.edge.b) {
            Index first=0, last=0;
            double best=nav_detail::inf;
            bool wraps=false;
            for (Index i: {src.edge.a,src.edge.b})
                for (Index j: {dst.edge.a,dst.edge.b}) {
                    const double cost=distance(src.p,net.nodes[i])+net.costs[i][j]
                                      +distance(net.nodes[j],dst.p);
                    const bool cut=net.wraps[i][j] || net.wrapsAt(src,i) || net.wrapsAt(dst,j);
                    if (cost<best || (cost==best && wraps && !cut)) {
                        best=cost;
                        first=i;
                        last=j;
                        wraps=cut;
                    }
                }
            if (!std::isfinite(best)) return {};
            for (Index i=first; i!=last; i=net.via[i][last]) append(net.nodes[i]);
            append(net.nodes[last]);
        }
        append(dst.p);
    }
    append(end);
    return out;
}
} // namespace r17

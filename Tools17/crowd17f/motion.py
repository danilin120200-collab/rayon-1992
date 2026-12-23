"""Drive the rigged ensemble in the post-HUD component. No input, scoring or collision logic lives here."""
import json
def extend(body,d,hud,B,u,var,scratch):
 root=scratch/'crowd17f'
 roster=json.loads((root/'roster.json').read_text('utf8'))
 cast=json.loads((root/'installed.json').read_text('utf8'))
 keys=set(map(str,B.list_member_variable_names(hud)))
 def ref(k,cls):
  if k not in keys:assert B.add_member_variable(hud,k,B.get_object_reference_type(cls)),k
 for prop in ['ShowPlantF','ShowClubF','FilmClubF','FilmWorksF']:var(hud,prop,'bool')
 for prop in ['TimeFilmF']:var(hud,prop,'double')
 start="""
 (set !FilmClubF (K.ParseParam (K.GetCommandLine) "RayonClubF"))
 (set !FilmWorksF (K.ParseParam (K.GetCommandLine) "RayonForgeF"))
 (set !TimeFilmF now)
 """
 tick=''
 zones={'Club':[],'Plant':[]}
 play={k:[] for k in zones}
 for i,(name,(_,_,_,_,_,n,ctrl)) in enumerate(roster.items()):
  member='ArtistF'+name
  mesh='BonesF'+name
  zone='Plant' if ctrl or name=='Nikolay' else 'Club'
  ref(member,u.Actor)
  ref(mesh,u.SkeletalMeshComponent)
  zones[zone].append(member)
  asset=cast[name]['clip']
  start+=f"""
 (bind lookupF{i} (G.GetAllActorsWithTag "MH17F_{name}"))
 (if (== (KismetArrayLibrary.Array_Length lookupF{i}) 1)
   (set !{member} (KismetArrayLibrary.Array_Get lookupF{i} 0))
   (bind (castF{i} foundF{i}) (cast ~/Game/Logic/BP_MH17~ @{member} :!pure true))
   (if foundF{i}
    (set !{mesh} (~/Game/Logic/BP_MH17.Body17~ castF{i}))
    (S.PlayAnimation @{mesh} "{asset}" true)
    {f'(S.SetPlayRate @{mesh} 0.0)' if n else ''}
    (K.PrintString "17F.{name}.Bound" false true)
 """
  for j,(tag,bone,path) in enumerate(cast[name]['kit']):
   key='GearF'+tag.split('_')[-1]
   array=f'gearListF{i}z{j}'
   ref(key,u.Actor)
   zones[zone].append(key)
   start+=f"""
    (bind {array} (G.GetAllActorsWithTag "{tag}"))
    (if (== (KismetArrayLibrary.Array_Length {array}) 1)
      (set !{key} (KismetArrayLibrary.Array_Get {array} 0))
      (if (A.K2_AttachToComponent @{key} @{mesh} "{bone}" "SnapToTarget" "SnapToTarget" "SnapToTarget" false)
        (K.PrintString "17F.{tag}.Equipped" false true)))
 """
  start+='))\n'
  if not n:continue
  if name=='Misha':
   # CounterBeat is signed and ranges from -1 (right) to +1 (left).
   play[zone].append(f"""
  (if (and (K.IsValid @{mesh}) (K.IsValid @Misha11Body))
    (bind (mxF myF mzF) (M.BreakVector (A.K2_GetActorLocation @Misha11Body)))
    (A.K2_SetActorLocationAndRotation @{member} (M.MakeVector mxF myF 70.0) (M.MakeRotator 0.0 0.0 180.0) false true)
    (S.SetPosition @{mesh} (M.FClamp (- 1.0 @CounterBeat) 0.0 2.0) false))
""")
   continue
  period=n/30
  snippet=f"""
  (if (K.IsValid @{mesh})
   (bind phaseF{i} (M.Fraction (/ now {period:.9f})))
   (S.SetPosition @{mesh} (* phaseF{i} {period:.9f}) false)
 """
  if ctrl:
   snippet+=f"""
   (bind turnF{i} (* phaseF{i} 360.0))
   (bind weightF{i} (M.FClamp (+ 0.7 (* 0.92 (M.DegSin (+ turnF{i} {float(87*i):.2f})))) 0.0 1.0))
 """
   for j,(_,_,_,mid,stroke,offset) in enumerate(ctrl):
    k=str(i)+'LR'[j]
    weight=f'weightF{i}' if j==i%2 else f'(- 1.0 weightF{i})'
    rate=3.0 if j==i%2 else 4.0
    snippet+=f"""
   (if (K.IsValid @Crank15{k})
     (bind powerF{k} (* {weight} (M.DegSin (+ (* turnF{i} {rate:.1f}) {float(offset):.1f}))))
     (A.K2_SetActorRotation @Crank15{k} (M.MakeRotator 0.0 (+ {float(mid):.1f} (* {float(stroke):.1f} powerF{k})) -90.0) true))
 """
  if name=='Sasha':
   # Two successive impacts at 120 and 300 degrees. An exponentially damped return.
   snippet+=f"""
   (bind strikeF (M.Fraction (+ (* 2.0 phaseF{i}) 0.33333333)))
   (bind swingF (* (M.DegSin (* 180.0 strikeF)) (- 1.0 strikeF) (- 1.0 strikeF)))
   (if (K.IsValid @FightBag) (A.K2_SetActorRotation @FightBag (M.MakeRotator (* -14.1 swingF) 0.0 0.0) true))
 """
  play[zone].append(snippet+')')
 for group,cond in [('Plant','(and (< yy -10100.0) (> yy -18100.0) (< xx 350.0) (> xx -6700.0))'),('Club','(and (> yy 9500.0) (< yy 16000.0) (< xx 1180.0) (> xx -5250.0))')]:
  tick+=f"""
 (bind visit{group}F {cond})
 (if (!= visit{group}F @Show{group}F)
   (set !Show{group}F visit{group}F)
 """
  for key in zones[group]:
   tick+=f'   (if (K.IsValid @{key}) (A.SetActorHiddenInGame @{key} (not visit{group}F)))\n'
  tick+=f')\n (if visit{group}F '+''.join(play[group])+')\n'
 # Separate development-only switches drive the existing photographic camera in the packaged game.
 tick+="""
 (if (or @FilmClubF @FilmWorksF)
  (bind fcTimeF (- now @TimeFilmF))
  (set !AutoMode 9)
  (set !Photo true)
  (if (< fcTimeF 0.4)
   (A.K2_SetActorLocationAndRotation pawn (M.SelectVector (-2680.0 13210.0 93.0) (-3610.0 -12800.0 101.0) @FilmClubF) (M.MakeRotator 0.0 0.0 0.0) false true))
  (if @FilmClubF
   (set !Goal (M.SelectVector (-1170.0 12940.0 146.0) (M.SelectVector (-1674.0 12402.0 222.0) (-1700.0 13266.0 148.0) (< fcTimeF 6.0)) (< fcTimeF 3.5)))
   (set !LeavePoint (M.SelectVector (-977.0 12939.0 116.0) (M.SelectVector (-1457.0 12400.0 181.0) (-1500.0 13258.0 121.0) (< fcTimeF 6.0)) (< fcTimeF 3.5)))
   (set !TestTimer 51.0))
  (if @FilmWorksF
   (set !Goal (M.SelectVector (-3667.2 -14481.0 153.4) (M.SelectVector (-3755.6 -15097.0 174.3) (-2807.9 -15260.9 151.8) (< fcTimeF 6.0)) (< fcTimeF 3.5)))
   (set !LeavePoint (M.SelectVector (-3510.0 -14686.1 123.2) (M.SelectVector (-3495.1 -15495.7 111.1) (-2956.3 -15475.4 136.1) (< fcTimeF 6.0)) (< fcTimeF 3.5)))
   (set !TestTimer 55.0))
  (if (> fcTimeF 1.0) (K.ExecuteConsoleCommand "Shot"))
  (if (> fcTimeF 8.5) (K.ExecuteConsoleCommand "Quit")))
 """
 B.compile_blueprint(hud)
 site=d('(set !Standby17 true)')
 mark=d('(set !GroundLast17 (- zz half134))')
 assert body.count(site)==1 and body.count(mark)==1
 body=body.replace(site,site+d(start)).replace(mark,d(tick)+mark)
 assert body.count('(')==body.count(')')
 return body

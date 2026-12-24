invoke('yard17r/editor','run')
report('CrossRail and linen installed')
# Reuse the checked collision function from the map pass, with the current actor dictionary.
code=(scratch/'district17r.py').read_text('utf-8-sig')
cube=E.load_asset('/Engine/BasicShapes/Cube')
result={}
exec(code[code.index('def solid('):code.index("solid('ClubMarquee")])
solid('CoatRack17R',(-2022.,13936.9,172.4),(9.,366.,18.))
for i in range(3):
    for j in range(3):
        solid('CoatHook17R_%d_%d'%(i,j),(-2030.7,13814.4+122.5*i+39.6*(j-1),172.2),(12.,3.4,11.7))
solid('MirrorFrames17R',(-736.5,12500.,183.6),(13.,999.,158.))
for i,z in enumerate([29.8,77.1]):solid('HeatPipe17R_'+str(i),(-2851.8,12191.2,z),(6.6,904.,6.6))
solid('ParkSign17R',(-3234.9,-12759.4,213.7),(8.,84.,84.))
for i,y in enumerate((-13712.,-12512.)):solid('ParkIsland17R_'+str(i),(-2006.1,y,8.4),(50.9,487.,16.6))
for j in range(6):solid('GatePost17R_'+str(j),(-864.1,-13998.+351.4*j,106.1),(32.4,31.2,212.5))
(scratch/'district17r/hulls.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
waitstage('driver')

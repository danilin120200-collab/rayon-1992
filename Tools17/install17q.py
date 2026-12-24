"""Write the two Blueprints against the exact P2 source. Verify latent actions and referenced clips."""
base=scratch/'baseline17q'
h=(base/'Block16.dsl').read_text('utf-8-sig')
d=(base/'YardDriver17.dsl').read_text('utf-8-sig')
for folder in ('yard17q','people17q','plant17q','vaz17q'):
    h,d=invoke(folder+'/patch','apply',h,d)
invoke('vaz17q/patch','install_fields',driver,hud)
def write(bp,s,name,markers):
    assert s.count('(')==s.count(')')
    (scratch/('combined17q'+name+'.dsl')).write_text(s,encoding='utf8',newline='\n')
    B.compile_blueprint(bp)
    report('Compiling',name,len(s))
    result=str(D.call_method('Write',(bp.get_path_name(),s,'EventGraph')))
    (scratch/('compilation17q'+name+'.txt')).write_text(result,'utf8')
    report('Written',name,result[-580:])
    assert 'entry_fallbacks: 0' in result and not ('error' in result.lower() and 'diagnostic' in result.lower()),result[-1000:]
    B.compile_blueprint(bp)
    after=str(D.call_method('Read',(bp.get_path_name(),'EventGraph',False)).dsl)
    (scratch/('after17q'+name+'.dsl')).write_text(after,'utf8')
    for tok in ('SetPosition','PlayAnimation','SetPlayRate','SetAnimInstanceClass','SetHiddenInGame','SetBlendSpacePosition','PrintString','SetActorLocation','AttachToComponent','/Game/Motion17/','ExecuteConsoleCommand','KismetSystemLibrary.Delay',*markers):
        assert after.count(tok)==s.count(tok),(name,tok,s.count(tok),after.count(tok))
    for tok in markers:assert tok in after,tok
    report('Graph verified',name,len(after))
write(hud,h,'Hud',('17Q.Side.Start','RayonFleet17Q','17Q.Street','Balcony133.Leave'))
write(driver,d,'Driver',('A17_LockerTakeQ','A17_LockerStoreQ','A17_ClimbQ','A17_DismountQ','17Q.SlowFrame','A17_HornQ','17Q.Depot.Cashier','17Q.Bundle.Bound'))
for bp in (hud,driver):assert E.save_loaded_asset(bp,False)
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Street/Block')
for path,text in ((src,d),(src.parent/'Block16.dsl',h)):
    text='\n'.join(l.rstrip() for l in text.splitlines())+'\n'
    path.write_text(text,encoding='utf8',newline='\n')
    report('SAVED',path.name,hashlib.sha256(path.read_bytes()).hexdigest())

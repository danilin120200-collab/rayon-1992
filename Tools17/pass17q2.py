"""One driver write for the measured two-hand support. Keep the validated HUD unchanged."""
def update():
    invoke('vaz17q/refine','run')
attempt('cabins',update)
def recompile():
    old=(scratch/'stage1q.dsl').read_text('utf-8-sig')
    s=invoke('yard17q/support','adjust',old)
    assert src.read_text('utf-8-sig') in (old,s)
    assert s.count('(')==s.count(')')
    report('Compiling driver',len(s))
    result=str(D.call_method('Write',(driver.get_path_name(),s,'EventGraph')))
    (scratch/'compilation17q2.txt').write_text(result,'utf8')
    assert 'entry_fallbacks: 0' in result and not ('error' in result.lower() and 'diagnostic' in result.lower()),result[-1000:]
    B.compile_blueprint(driver)
    out=str(D.call_method('Read',(driver.get_path_name(),'EventGraph',False)).dsl)
    (scratch/'after17q2.dsl').write_text(out,'utf8')
    for tok in ('SetPosition','PlayAnimation','SetPlayRate','SetAnimInstanceClass','SetHiddenInGame','SetBlendSpacePosition','PrintString','SetActorLocation','AttachToComponent','/Game/Motion17/','A17_LockerTakeQ','A17_ClimbQ','A17_DismountQ','17Q.Check.ClearStreet','17Q.Release.PalmErrorCm','A17_HornQ','17Q.Depot.Cashier','17Q.Bundle.Bound'):
        assert out.count(tok)==s.count(tok),(tok,s.count(tok),out.count(tok))
    assert E.save_loaded_asset(driver,False)
    assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Street/Block')
    src.write_text(s,encoding='utf8',newline='\n')
    report('SAVED',src.name,hashlib.sha256(src.read_bytes()).hexdigest())
attempt('driver',recompile)

"""One map transaction, all patches issued against the frozen 17M gameplay graph."""
import runpy
def job(name):
    unit=runpy.run_path(str(scratch/(name+'.py')),run_name='art17p')
    return unit['run'](driver) if name in ('denis17p/roots','yard17p/polish') else unit['run']()
def graph():
    updated=initial
    for name in ('denis17p/follow','denis17p/roots','yard17p/polish','vaz17p/roadtest'):
        fn=runpy.run_path(str(scratch/(name+'.py')),run_name='art17p')['patch']
        updated=fn(updated)
        assert fn(updated)==updated
    (scratch/'combined17p2.dsl').write_text(updated,encoding='utf8',newline='\n')
    B.compile_blueprint(driver)
    report('Compiling',len(updated))
    result=str(D.call_method('Write',(driver.get_path_name(),updated,'EventGraph')))
    (scratch/'compilation17p2.txt').write_text(result,'utf8')
    report('Written',result[-640:])
    assert 'entry_fallbacks: 0' in result and not ('error' in result.lower() and 'diagnostic' in result.lower()),result[-1000:]
    after=str(D.call_method('Read',(driver.get_path_name(),'EventGraph',False)).dsl)
    (scratch/'after17p2.dsl').write_text(after,'utf8')
    for token in ('SetPosition','PlayAnimation','SetPlayRate','SetAnimInstanceClass','SetHiddenInGame','SetBlendSpacePosition','PrintString','SetActorLocation','AttachToComponent','/Game/Motion17/','A17_LockerN','A17_GloveRoundN','A17_GloveRopesN','A17_GlovePartnerN','17P.Bench.Fracture','17P.Grip'):
        assert after.count(token)==updated.count(token),(token,updated.count(token),after.count(token))
    report('Graph verified',len(after))
    return updated
for name in ['plant17p/meters17p','plant17p/hats17p','denis17p/retouch','denis17p/roots','yard17p/polish']:
    attempt(name.split('/')[-1],lambda:job(name))
updated=attempt('graph',graph)
assert E.save_loaded_asset(driver,False)
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Street/Block')
src.write_text(updated,encoding='utf8',newline='\n')
report('SAVED',hashlib.sha256(src.read_bytes()).hexdigest())

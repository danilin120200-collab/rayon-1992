"""One map transaction, all patches issued against the frozen 17M gameplay graph."""
import runpy
def wait_for(flag,seconds=700):
    path=scratch/flag
    finish=time.monotonic()+seconds
    report('await',path.name)
    while not path.is_file() and time.monotonic()<finish: time.sleep(1.)
    assert path.is_file(),flag
def editor(folder):
    sub=scratch/folder
    sys.path.insert(0,str(sub))
    try:
        unit=runpy.run_path(str(sub/'editor.py'),run_name='art17p')
        unit['run']()
    finally:sys.path.pop(0)
def graph():
    updated=runpy.run_path(str(scratch/'assemble17p.py'),run_name='art17p')['assemble'](initial,driver)
    (scratch/'combined17p.dsl').write_text(updated,encoding='utf8',newline='\n')
    B.compile_blueprint(driver)
    report('Compiling',len(updated))
    result=str(D.call_method('Write',(driver.get_path_name(),updated,'EventGraph')))
    (scratch/'compilation17p.txt').write_text(result,'utf8')
    report('Written',result[-640:])
    assert 'entry_fallbacks: 0' in result and not ('error' in result.lower() and 'diagnostic' in result.lower()),result[-1000:]
    after=str(D.call_method('Read',(driver.get_path_name(),'EventGraph',False)).dsl)
    (scratch/'after17p.dsl').write_text(after,'utf8')
    for token in ('SetPosition','PlayAnimation','SetPlayRate','SetAnimInstanceClass','SetHiddenInGame','SetBlendSpacePosition','PrintString','SetActorLocation','AttachToComponent','/Game/Motion17/','A17_LockerN','A17_GloveRoundN','A17_GloveRopesN','A17_GlovePartnerN','17P.Bench.Fracture','17P.Grip'):
        assert after.count(token)==updated.count(token),(token,updated.count(token),after.count(token))
    report('Graph verified',len(after))
    return updated
for folder in ['denis17p','plant17p','vaz17p','yard17p','curtains17p']:
    wait_for(folder+'.ready')
    attempt(folder,lambda:editor(folder))
wait_for('graph17p.ready')
updated=attempt('graph',graph)
assert E.save_loaded_asset(driver,False)
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Street/Block')
src.write_text(updated,encoding='utf8',newline='\n')
report('SAVED',hashlib.sha256(src.read_bytes()).hexdigest())

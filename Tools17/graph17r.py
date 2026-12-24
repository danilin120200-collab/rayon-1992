"""Compile, round-trip and save together to avoid partial changes on a failed graph."""
h,d=invoke('combine17r','assemble',scratch)
active_log=(scratch/'polish17r.log').read_text('utf8')
if 'FAILED graph' in active_log and 'Written Hud ' in active_log:
    live17rCompiled=tuple(n for n in ('Hud','Driver') if 'Written '+n+' ' in active_log
                         and (scratch/('after17r'+n+'.dsl')).exists()
                         and (scratch/('after17r'+n+'.dsl')).stat().st_mtime>=(scratch/('compilation17r'+n+'.txt')).stat().st_mtime)
if 'live17rCompiled' not in globals():
    for folder in ('district17r','gym17r','vaz17r','yard17r'):
        invoke(folder+'/patch','install_fields',hud,driver)
report('Registered 17R fields')
def write(bp,s,name,markers):
    assert s.count('(')==s.count(')')
    source=scratch/('combined17r'+name+'.dsl')
    checked=scratch/('after17r'+name+'.dsl')
    if name in globals().get('live17rCompiled',()) and source.read_text('utf8')==s:
        # A retry is only allowed in this editor session with the same graph.
        after=str(D.call_method('Read',(bp.get_path_name(),'EventGraph',False)).dsl)
        assert after==checked.read_text('utf8')
        assert 'entry_fallbacks: 0' in (scratch/('compilation17r'+name+'.txt')).read_text('utf8')
    else:
        source.write_text(s,encoding='utf8',newline='\n')
        B.compile_blueprint(bp)
        report('Compiling',name,len(s))
        result=str(D.call_method('Write',(bp.get_path_name(),s,'EventGraph')))
        (scratch/('compilation17r'+name+'.txt')).write_text(result,'utf8')
        report('Written',name,result[-580:])
        assert 'entry_fallbacks: 0' in result and not ('error' in result.lower() and 'diagnostic' in result.lower()),result[-1000:]
        B.compile_blueprint(bp)
        after=str(D.call_method('Read',(bp.get_path_name(),'EventGraph',False)).dsl)
        checked.write_text(after,'utf8',newline='\n')
    for tok in ('SetPosition','PlayAnimation','SetPlayRate','SetAnimInstanceClass','SetHiddenInGame','SetBlendSpacePosition','PrintString','SetActorLocation','AttachToComponent','/Game/Motion17/','ExecuteConsoleCommand','KismetSystemLibrary.Delay',*markers):
        assert after.count(tok)==s.count(tok),(name,tok,s.count(tok),after.count(tok))
    for tok in markers:assert tok in after,tok
    report('Graph verified',name,len(after))
    assert 'Denis' not in after and 'Viktor' not in after
# UE canonicalizes temporary bindings such as lookupIvan into _outactors_54.
write(hud,h,'Hud',('17R.Side.Transfer','17R.Gate.BumperCm','17R.District.End','Balcony133.Leave','self.Ivan','"Ivan"'))
write(driver,d,'Driver',('A17_LockerTakeR','A17_LockerStoreR','A17_CrossRailR','A17_GlovePartnerR','A17_GloveRopesR','A17_DriverR','17R.Horn.Cancel','17R.Horn.PalmDelta','17R.Descend.Begin','17R.PartnerCollider17R.Bound','BP_BlockHUD.Ivan'))
for bp in (hud,driver):assert E.save_loaded_asset(bp,False)
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Street/Block')
for path,text in ((src,d),(src.parent/'Block16.dsl',h)):
    text='\n'.join(l.rstrip() for l in text.splitlines())+'\n'
    path.write_text(text,encoding='utf8',newline='\n')
    report('SAVED',path.name,hashlib.sha256(path.read_bytes()).hexdigest())

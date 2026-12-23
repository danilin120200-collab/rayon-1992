"""Build a fresh launcher and stream the actual Win64 stage into a stored ZIP.

Run work/pack17c.ps1 after UAT has finished. No editor, game or external service
is started. SourceCheck is offline and only reads the template and fixtures.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
ROOT = WORK.parent
PROJECT = ROOT / "lab17/Rayon1992"
STAGE = ROOT / "Rayon1992_17e/Windows"
FINAL = ROOT / "outputs/Rayon1992_0.17_Preview2_Win64.zip"
TEMPLATE = WORK / "portable16"
ENGINE = WORK / "Engine"
INSTALL = Path("D:/Epic Games/UE_5.9/Engine")
PAK = "Rayon1992/Content/Paks/Rayon1992-Windows.pak"
BIN = "Engine/Binaries/Win64/"
EXE = BIN + "UnrealGame.exe"
PREFIX = "Rayon1992/"
GAME = PREFIX + "Game/"
CHUNK = 1024 * 1024
MSVC = """concrt140.dll msvcp140.dll msvcp140_1.dll msvcp140_2.dll
msvcp140_atomic_wait.dll msvcp140_codecvt_ids.dll vccorlib140.dll vcruntime140.dll
vcruntime140_1.dll vcruntime140_threads.dll""".split()
RUNTIME = {
    EXE, PAK, BIN+"tbb12.dll", BIN+"tbbmalloc.dll",
    "Engine/Binaries/ThirdParty/Ogg/Win64/VS2015/libogg_64.dll",
    "Engine/Binaries/ThirdParty/Vorbis/Win64/VS2015/libvorbis_64.dll",
    "Engine/Binaries/ThirdParty/Vorbis/Win64/VS2015/libvorbisfile_64.dll",
    "Engine/Binaries/ThirdParty/Windows/XAudio2_9/x64/xaudio2_9redist.dll",
    "Engine/Config/StagedBuild_Rayon1992.ini",
    "Engine/Content/Renderer/TessellationTable.bin",
    "Engine/Content/Slate/Cursor/invisible.cur",
    "Engine/Plugins/NNE/NNERuntimeORT/Binaries/ThirdParty/Onnxruntime/Win64/onnxruntime.dll",
    BIN+"DML/x64/DirectML.dll",
}
REQUIRED = {
    "Engine/GlobalShaderCache-PCD3D_SM5.bin",
    "Rayon1992/Content/ShaderArchive-Global-PCD3D_SM5-PCD3D_SM5.ushaderbytecode",
    "Rayon1992/Content/ShaderArchive-Rayon1992-PCD3D_SM5-PCD3D_SM5.ushaderbytecode",
    "Rayon1992/Content/Street/Block.umap",
    "Rayon1992/Content/Logic/BP_BlockHUD.uasset",
    "Rayon1992/Content/Logic/BP_MH17.uasset",
    "Rayon1992/Content/MetaHumans/VictorEpic132/Body/SKM_VictorEpic132_BodyMesh.uasset",
    "Rayon1992/Content/MetaHumans/VictorEpic132/Face/SKM_VictorEpic132_FaceMesh.uasset",
    "Rayon1992/Content/Logic/BP_YardDriver17.uasset",
    "Rayon1992/Content/Cast/Wardrobe17/SK_Training17E.uasset",
    "Rayon1992/Content/Motion17/BS_Sample17.uasset",
    "Rayon1992/Content/Motion17/A17_Gasp_Walk.uasset",
    "Rayon1992/Content/Motion17/A17_Gasp_Run.uasset",
    "Rayon1992/Content/Cast/Wardrobe17/SK_Courtyard17.uasset",
    "Rayon1992/Content/Motion17/A17_Gasp_TurnL.uasset",
    "Rayon1992/Content/Motion17/A17_Gasp_TurnR.uasset",
    "Rayon1992/Content/Motion17/A17_Gasp_Rest.uasset",
    "Rayon1992/Content/Motion17/A17_Gasp_Relaxed.uasset",
    "Rayon1992/Content/Motion17/A17_Gasp_Jog.uasset",
    "Rayon1992/Content/Motion17/A17_Greet.uasset",
    "Rayon1992/Content/Motion17/A17_StairsUp.uasset",
    "Rayon1992/Content/Motion17/A17_StairsDown.uasset",
    "Rayon1992/Content/Motion17/A17_TakeC.uasset",
    "Rayon1992/Content/Courtyard/SM_Cap17C.uasset",
    "Rayon1992/Content/Courtyard/SM_Frame17E.uasset",
    "Rayon1992/Content/Cast/Wardrobe17/MI_GroomHero17C.uasset",
    *{"Rayon1992/Content/Motion17/A17_"+name+"C.uasset" for name in
      ("Buy Return Give Bench Sofa Crouch CrouchWalk Jump Fall Land Vault Climb "
       "Driver Radio Board BoardR Refuel Wash Brush FaceWash FaceBrush").split()},
}


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def source_file(path):
    check(path.is_file() and path.stat().st_size>0, f"Missing or empty file {path}")
    return path


def engine_file(name):
    return source_file(next((p/name for p in (ENGINE, INSTALL) if (p/name).is_file()), ENGINE/name))


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(CHUNK), b''):
            h.update(b)
    return h.hexdigest()


def clean(name):
    check(not any(c in name for c in ('\\',':','\0')) and all(item not in ('','.','..')
          and item.casefold() not in ('saved','intermediate','deriveddatacache','qa','backup')
          for item in name.split('/')), "Unsafe name "+name)
    return name


def allowed(name):
    """Only the main executable and the exact game PAK can pass this boundary."""
    p=PurePosixPath(name)
    if name in (EXE,PAK):
        return True
    if p.suffix.lower() in ('.pak','.exe','.sig','.ucas','.utoc','.cmd','.bat','.ps1',
                            '.pdb','.obj','.map','.log','.dmp','.zip','.bak','.sav','.old'):
        return False
    if any(s.casefold() in ('saved','intermediate','deriveddatacache','qa','backup','symbols')
           for s in p.parts):
        return False
    if name.startswith('Engine/Binaries/ThirdParty/Vulkan/'):
        return False  # This is the DX11 launcher. Remove only the Vulkan validation layer payload.
    return name.startswith(('Engine/Binaries/','Engine/Config/','Engine/Content/','Engine/Plugins/',
                            'Rayon1992/Plugins/','Rayon1992/Binaries/'))


def runtime():
    source_file(STAGE/EXE)
    source_file(STAGE/PAK)
    check(sha(STAGE/EXE) == sha(engine_file('Binaries/Win64/UnrealGame.exe')),
          "Staged runtime does not match the project's UE 5.9 UnrealGame.exe")
    # Authoritative loose file inventory, including version-specific MetaHuman and NNE libs.
    manifests=list(STAGE.glob("Manifest_NonUFSFiles_*.txt"))
    if manifests:
        check(len(manifests)==1,"Multiple NonUFS manifests in the staging directory")
        raw=manifests[0].read_bytes()
        text=raw.decode('utf-16' if raw[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig')
        files=[s.split('\t',1)[0].strip().replace('\\','/') for s in text.splitlines() if s.strip()]
    else:
        files=[p.relative_to(STAGE).as_posix() for top in ('Engine','Rayon1992')
               for p in (STAGE/top).rglob('*') if p.is_file()]
    files=set(files)|{PAK,EXE}
    out={}
    for rel in sorted(files):
        if not allowed(rel):
            continue
        path=source_file(STAGE/clean(rel))
        check(path.resolve().is_relative_to(STAGE.resolve()),"Stage symlink "+rel)
        out[rel]=path
    check(not (RUNTIME-set(out)), "Incomplete stage "+str(sorted(RUNTIME-set(out))))
    for dll in MSVC:
        if BIN+dll not in out:
            out[BIN+dll]=engine_file('Binaries/ThirdParty/AppLocalDependencies/Win64/x64/Microsoft.VC.CRT/'+dll)
    out["Music/Menu.wav"]=source_file(WORK/"music135/Menu.wav")
    return out


def inspect_list(text):
    mount=re.search(r'with mount point "([^"]+)"',text)
    check(mount and mount[1].startswith('../../../'),"Cannot locate PAK mount")
    prefix=mount[1][9:]
    entries={prefix+m[1] for m in re.finditer(r'"([^"]+)" offset: \d+, size: \d+ bytes',text)}
    missing=REQUIRED-entries
    check(not missing,"Missing 0.17 cooked content "+str(sorted(missing)))
    people=[n for n in entries if '/SM_Cast17C_' in n and n.endswith('.uasset')]
    new_people=[n for n in entries if '/SM_Cast17E_' in n and n.endswith('.uasset')]
    check(len(new_people)==62 and len(people)>=24, f"Unexpected cast meshes {len(people)} + {len(new_people)}")
    print("Cast",len(new_people),"new geometry and",len(people),"retained meshes")
    clips=sorted(x for x in entries if x.startswith("Rayon1992/Content/Motion17/") and x.endswith('.uasset'))
    check(clips,"No packaged 0.17 animation assets")
    print("PAK",len(entries),"entries. Motion17:",", ".join(PurePosixPath(p).stem for p in clips),flush=True)
    print("GASP",sum('/A17_Gasp_' in p for p in clips),"clips; greeting",any('/A17_Greet.' in p for p in clips),
          "handoff",any('/A17_TakeC.' in p for p in clips),flush=True)


def run_hidden(argv,**kwargs):
    subprocess.run([str(s) for s in argv],check=True,cwd=HERE,creationflags=subprocess.CREATE_NO_WINDOW,**kwargs)


def inspect_pak():
    listing=HERE/'current-pak-list.txt'
    with listing.open('wb') as log:
        run_hidden([engine_file('Binaries/Win64/UnrealPak.exe'),STAGE/PAK,'-List','-unattended',
                    '-NoLogTimes','-abslog='+str(HERE/'current-pak.log')],stdout=log,stderr=subprocess.STDOUT)
    inspect_list(listing.read_text('utf8',errors='replace'))


def template(exe_size,pak_size):
    launch=(TEMPLATE/'Launch.cs').read_text('utf-8-sig')
    menu=(TEMPLATE/'Menu.cs').read_text('utf-8-sig')
    manifest=(TEMPLATE/'Launch.manifest').read_text('utf-8-sig')
    check(launch.count('__EXE_SIZE__')==launch.count('__PAK_SIZE__')==1,"Unexpected bootstrap template")
    launch=(launch.replace("0.16.0.0","0.17.0.0").replace("Playtest_016","Playtest_017_Preview")
            .replace('Игровая сборка для тестирования','0.17-preview 2 · TEST')
            .replace('__EXE_SIZE__',str(exe_size)).replace('__PAK_SIZE__',str(pak_size)))
    manifest=manifest.replace('0.16.0.0','0.17.0.0')
    menu=menu.replace('ТЕСТОВАЯ СБОРКА    /    0.16','ТЕСТОВАЯ СБОРКА    /    0.17-preview 2')
    menu=menu.replace('Text="Район-1992  •  После дождя";','Text="Район-1992  •  0.17-preview 2  •  После дождя";')
    check('0.17-preview' in menu and '0.16' not in menu+launch+manifest,"Stale launcher label")
    check('-dx11' in launch and '--check' in launch and '0.17.0.0' in manifest,"Lost bootstrap settings")
    return {"Launch.cs":launch,"Menu.cs":menu,"Launch.manifest":manifest}


def compile_launcher(out,folder):
    sources=template(out[EXE].stat().st_size,out[PAK].stat().st_size)
    for name,value in sources.items():
        (folder/name).write_text(value,'utf-8-sig')
    csc=source_file(Path(os.environ["SystemRoot"])/"Microsoft.NET/Framework64/v4.0.30319/csc.exe")
    launcher=folder/"Rayon1992.exe"
    run_hidden([csc,"/nologo","/target:winexe","/platform:x64","/optimize+","/codepage:65001",
                "/out:"+str(launcher),"/win32manifest:"+str(folder/'Launch.manifest'),
                "/win32icon:"+str(TEMPLATE/'rayon.ico'),"/resource:"+str(TEMPLATE/'yard.jpg')+",courtyard",
                "/reference:System.Drawing.dll","/reference:System.Windows.Forms.dll",
                folder/'Launch.cs',folder/'Menu.cs',TEMPLATE/'MenuMusic.cs'])
    return source_file(launcher)


def docs():
    guide=(HERE/'START_RU.txt').read_text('utf-8-sig')
    guide=guide.replace('0.17-preview  ·','0.17-preview 2  ·')
    check('0.17-preview' in guide and 'TEST' in guide,"Outdated launch guide")
    credits=(PROJECT/'CREDITS.md').read_text('utf-8-sig')
    # Scope the previous prototype's statement about its custom rig to that version.
    original="Геометрия головы и кистей персонажей адаптирована"
    if original in credits:
        credits=credits.replace(original,"Для прежней модели до 0.17 применялся следующий подход. "+original,1)
    credits += ("\n\n## Версия 0.17-preview\n\n"
                "В тестовой сцене использованы материалы Epic Games для Unreal Engine 5.9, "
                "персонаж MetaHuman VictorEpic132 и анимации на основе набора UEFNAnimPreset. "
                "Для подготовки движений также использован проект Epic Game Animation Sample.\n")
    return {PREFIX+"START_RU.txt":guide.replace('\n','\r\n').encode('utf-8-sig'),
            GAME+"CREDITS.md":credits.encode('utf8')}


def verify(path,expected=None):
    with zipfile.ZipFile(path,'r') as z:
        infos=z.infolist()
        names={clean(i.filename) for i in infos}
        check(len(infos)==len({s.casefold() for s in names}),"Duplicate ZIP members")
        check(all(i.compress_type==zipfile.ZIP_STORED and not i.flag_bits & 1 and
                  i.file_size==i.compress_size and i.file_size>0 for i in infos),"Not a plain stored ZIP")
        needed={GAME+s for s in RUNTIME | {BIN+s for s in MSVC} | {"CREDITS.md","Music/Menu.wav"}}
        needed.update((PREFIX+"Rayon1992.exe",PREFIX+"START_RU.txt"))
        check(needed<=names,"Missing ZIP members "+str(sorted(needed-names)))
        for name in names-needed:
            check(name.startswith(GAME) and allowed(name[len(GAME):]),"Unexpected member "+name)
        if expected is not None:
            check({i.filename:i.file_size for i in infos}==expected,"ZIP inventory mismatch")
        check(b"0.17-preview" in z.read(PREFIX+"START_RU.txt"),"Wrong build guide")
        check(z.testzip() is None,"ZIP CRC failure")
        print("Verified",len(infos),"stored ZIP entries",path.stat().st_size,"bytes",flush=True)


def pack():
    check(not FINAL.exists(),"Output already exists. Keep or relocate it before creating another preview.")
    FINAL.parent.mkdir(exist_ok=True)
    payload=runtime()
    before={n:(p.stat().st_size,p.stat().st_mtime_ns) for n,p in payload.items()}
    inspect_pak()
    with tempfile.TemporaryDirectory(prefix="pack-",dir=HERE) as temp:
        folder=Path(temp)
        launcher=compile_launcher(payload,folder)
        pending=folder/"preview.zip.part"
        files={GAME+k:p for k,p in payload.items()}
        files[PREFIX+"Rayon1992.exe"]=launcher
        text=docs()
        sizes={n:p.stat().st_size for n,p in files.items()}
        sizes.update({n:len(b) for n,b in text.items()})
        check(shutil.disk_usage(folder).free>sum(sizes.values())+1024*1024,"Insufficient space for stored ZIP")
        with zipfile.ZipFile(pending,'x',compression=zipfile.ZIP_STORED,allowZip64=True) as z:
            for name,b in text.items():
                z.writestr(clean(name),b)
            for name,p in sorted(files.items()):
                info=zipfile.ZipInfo.from_file(p,clean(name),strict_timestamps=False)
                info.compress_type=zipfile.ZIP_STORED
                with p.open('rb') as src,z.open(info,'w') as dst:
                    shutil.copyfileobj(src,dst,CHUNK)
        check(before=={n:(p.stat().st_size,p.stat().st_mtime_ns) for n,p in payload.items()},
              "Files changed during packaging")
        verify(pending,sizes)
        pending.rename(FINAL)  # On Win64 this fails if another writer already published the file.
    print(FINAL,"SHA256",sha(FINAL),flush=True)


def source_check():
    # No compiler, UnrealPak, game, registry changes, archive creation or extraction.
    template(500000001,4200000001)
    docs()
    for f in [TEMPLATE/'MenuMusic.cs',TEMPLATE/'rayon.ico',TEMPLATE/'yard.jpg',
              WORK/'music135/Menu.wav',engine_file("Binaries/Win64/UnrealPak.exe")]:
        source_file(f)
    for dll in MSVC:
        engine_file("Binaries/ThirdParty/AppLocalDependencies/Win64/x64/Microsoft.VC.CRT/"+dll)
    for f in ("Rayon1992.exe", "Engine/Binaries/Win64/old/UnrealGame.exe", PAK.replace(".pak","_1_P.pak"),
              "Rayon1992/Saved/SaveGames/RayonSlot1.sav", "Engine/Binaries/Win64/Archive.pak"):
        check(not allowed(f),"Stale file admitted "+f)
    check(all(allowed(f) for f in RUNTIME),"Runtime filter error")
    previous=WORK/"deliver16/files.txt"
    if previous.is_file():
        try:
            inspect_list(previous.read_text('utf8',errors='replace'))
        except ValueError as exc:
            check('BP_MH17' in str(exc),"Unexpected fixture failure")
        else:
            raise ValueError("Accepted old PAK listing")
    print("0.17-preview source checks OK. No build, archive or game started.")


if __name__=="__main__":
    task=sys.argv[1]
    if task=="sourcecheck":
        source_check()
    elif task=="inspect":
        print("Runtime payload files",len(runtime()),flush=True)
        inspect_pak()
    elif task=="pack":
        pack()
    elif task=="verify":
        verify(FINAL)
        print(FINAL,"SHA256",sha(FINAL))
    else:
        raise ValueError(task)

"""Build a fresh launcher and stream the actual Win64 stage into a stored ZIP.

Run work/pack17r.ps1 after UAT has finished. No editor, game or external service
is started. SourceCheck is offline and only reads the template and fixtures.
"""
import hashlib
import runpy
import json
from fnmatch import fnmatchcase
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
STAGE = ROOT / "Rayon1992_17r/Windows"
FINAL = ROOT / "outputs/17R/Rayon1992_0.17_Win64.zip"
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
ADDITIONS=runpy.run_path(str(WORK/'inventory17r.py'))['additions']()
MANIFEST=WORK/'changes17r.txt'
# Reading a guide and running offline source checks need no staged output.
# Inspect and Pack require the manifest emitted after the successful editor run.
CHANGES=set()
if MANIFEST.is_file():
    CHANGES={s.strip().replace(chr(92),'/') for s in MANIFEST.read_text('utf-8-sig').splitlines() if s.strip()}
RETAINED={"Rayon1992/Content/Courtyard/SM_"+name+".uasset" for name in (
    "Cabin17Q2Seven","Cabin17Q2Penny","Nina17R","VektorOffice17R",
    *("Headgear"+n+"17Q" for n in ("Boris","Oleg","Misha","Gleb","Igor")),
    *("Hatch17Q"+str(i) for i in range(5)))}
REQUIRED = {
    *ADDITIONS,*RETAINED,
    *{"Rayon1992/Content/Motion17/A17_"+n+".uasset" for n in
      ("LeverN","GloveRoundN","ClimbQ","DismountQ","ServiceLN","ServiceRN")},
    *CHANGES,
    "Rayon1992/Content/Courtyard/SM_Column17N.uasset",
    "Rayon1992/Content/Cast/Wardrobe17/MI_Ivan17R_Top.uasset",
    "Rayon1992/Content/Cast/Wardrobe17/MI_Ivan17R_Leg.uasset",
    "Rayon1992/Content/Sound/Horn17N.uasset",
    "Engine/GlobalShaderCache-PCD3D_SM5.bin",
    "Rayon1992/Content/ShaderArchive-Global-PCD3D_SM5-PCD3D_SM5.ushaderbytecode",
    "Rayon1992/Content/ShaderArchive-Rayon1992-PCD3D_SM5-PCD3D_SM5.ushaderbytecode",
    "Rayon1992/Content/Street/Block.umap",
    "Rayon1992/Content/Logic/BP_BlockHUD.uasset",
    "Rayon1992/Content/Logic/BP_MH17.uasset",
    "Rayon1992/Content/MetaHumans/VictorEpic132/Body/SKM_VictorEpic132_BodyMesh.uasset",
    "Rayon1992/Content/MetaHumans/VictorEpic132/Face/SKM_VictorEpic132_FaceMesh.uasset",
    "Rayon1992/Content/Logic/BP_YardDriver17.uasset",
    "Rayon1992/Content/Cast/Wardrobe17/SK_Training17I.uasset",
    "Rayon1992/Content/Motion17/BS_Sample17.uasset",
    "Rayon1992/Content/Motion17/A17_Gasp_Walk.uasset",
    "Rayon1992/Content/Motion17/A17_Gasp_Run.uasset",
    "Rayon1992/Content/Cast/Wardrobe17/SK_Courtyard17.uasset",
    "Rayon1992/Content/Motion17/A17_Gasp_TurnL.uasset",
    "Rayon1992/Content/Motion17/A17_Gasp_TurnR.uasset",
    "Rayon1992/Content/Motion17/A17_Gasp_Rest.uasset",
    "Rayon1992/Content/Motion17/A17_Gasp_Relaxed.uasset",
    "Rayon1992/Content/Motion17/A17_Gasp_Jog.uasset",
    "Rayon1992/Content/Motion17/A17_StairsUp.uasset",
    "Rayon1992/Content/Motion17/A17_StairsDown.uasset",
    "Rayon1992/Content/Motion17/A17_BorisF.uasset",
    "Rayon1992/Content/Motion17/A17_SergeyP.uasset",
    *{"Rayon1992/Content/Motion17/A17_"+name+"C.uasset" for name in
      ("Bench Sofa Jump Fall Land Vault "
       "Refuel FaceWash FaceBrush").split()},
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


def packaged_assets(entries):
    """Require each active family, but allow UE to prune individual unused variants."""
    content = "Rayon1992/Content/"
    local = PROJECT / "Content"
    missing_groups = []
    def family(title, patterns, minimum, expected=None):
        patterns = tuple(patterns)
        hits = {path for path in entries if any(fnmatchcase(path, content+pattern) for pattern in patterns)}
        if expected is None:
            expected = {content+p.relative_to(local).as_posix()
                        for pattern in patterns for p in local.glob(pattern) if p.is_file()}
        if not hits:
            missing_groups.append(title)
        unused = sorted(expected-hits)
        print(f"17R {title}: {len(hits)} packed, {max(minimum,len(expected))} authored",flush=True)
        if unused:
            print("  Omitted:", ", ".join(sorted(unused)),flush=True)
        elif len(hits)<minimum:
            print("  Fewer than the expected number of variants",flush=True)

    def prior_meshes(tag):
        manifest=WORK/("cast17"+tag.lower())/"parts.json"
        if not manifest.is_file():
            return None
        models=json.loads(manifest.read_text("utf-8-sig"))
        replacements=WORK/"cast17e/parts.json"
        if tag=="C" and replacements.is_file():
            newer=json.loads(replacements.read_text("utf-8-sig"))
            models={name:spec for name,spec in models.items() if name.replace("17C","17E") not in newer}
        return {content+"Courtyard/SM_"+name+"_"+spec["sha256"][:9]+".uasset"
                for name,spec in models.items() if "sha256" in spec and not re.search("Viktor|Neighbor|Antonovka",name,re.I)}

    family("cast 17C",["Courtyard/SM_Cast17C_*.uasset"],24,prior_meshes("C"))
    family("cast 17E",["Courtyard/SM_Cast17E_*.uasset"],62,prior_meshes("E"))
    family("interaction clips",["Motion17/A17_*F.uasset"],1, {content+"Motion17/A17_BorisF.uasset"})
    # Revision I replaces trunks only. The crown and leaf meshes still use F.
    crowns={content+p.relative_to(local).as_posix() for p in local.glob("Courtyard/SM_Canopy17F*.uasset") if "Timber" not in p.name}
    family("crowns",["Courtyard/SM_Canopy17F*.uasset"],17,crowns)
    check(len(crowns)==17 and crowns<=entries,"Missing crown assets")
    for label,pat,qty in (("Trunks","SM_Canopy17I*Timber_*.uasset",8),("Grass","SM_Sward17I*.uasset",9)):
        assets={content+p.relative_to(local).as_posix() for p in local.glob("Courtyard/"+pat)}
        check(len(assets)==qty and assets<=entries,"Missing "+label)
    for model in ["Lathe","SteamReturn","Workshops","SinkShelf","LandingGuard"]:
        check(content+"Courtyard/SM_"+model+"17I.uasset" in entries,"Missing model "+model)
    family("shrubs",["Courtyard/SM_Hedge17F*.uasset"],4)
    family("grass",["Courtyard/SM_Sward17I*.uasset"],9)
    family("facades",["Courtyard/SM_Joinery17G_*.uasset"],11)
    check(sum(fnmatchcase(p,content+"Courtyard/SM_Joinery17G_*.uasset") for p in entries)==11,"Incorrect joinery count")
    family("interior mapping",["Surface/M_Room17F_*.uasset"],1)
    family("garages",["Courtyard/SM_Coop92F*.uasset"],6)
    family("factory",["Courtyard/SM_"+kind+"17F*.uasset" for kind in
                       ("Selector","Extract","Blade","MachinePower","Checkpoint","ShiftKit")],6)
    family("gym",["Courtyard/SM_"+kind+"17F*.uasset" for kind in ("Corner","Trainer","Hydro")],3)
    family("workshop and gym materials",["Surface/M_"+kind+"17F*.uasset" for kind in
                                         ("Powder","RingVinyl","Fan")],3)
    family("protective gear",["Courtyard/SM_Kit17F*.uasset"],12,{content+p.relative_to(local).as_posix() for p in local.glob("Courtyard/SM_Kit17F*.uasset") if "hat" in p.name or "Petr" in p.name})
    for key,pattern,count in [("gloves","Courtyard/SM_Kit17G*.uasset",12),("shirt","Cast/Wardrobe17/SK_Courtyard17H.uasset",1),("cabling","Courtyard/SM_*Drop17G.uasset",2),("lathe","Courtyard/SM_Lathe17I.uasset",1)]:
        family(key,[pattern],count)
        check(sum(fnmatchcase(p,content+pattern) for p in entries)>=count,"Missing "+key)
    family("character material instances",["Cast/People17F/MI_*.uasset"],36)
    check(not missing_groups,"Missing full 17R groups: "+", ".join(missing_groups))


def inspect_list(text):
    mount=re.search(r'with mount point "([^"]+)"',text)
    check(mount and mount[1].startswith('../../../'),"Cannot locate PAK mount")
    prefix=mount[1][9:]
    entries={prefix+m[1] for m in re.finditer(r'"([^"]+)" offset: \d+, size: \d+ bytes',text)}
    missing=REQUIRED-entries
    check(not missing,"Missing 0.17 (17R) cooked content "+str(sorted(missing)))
    packaged_assets(entries)
    clips=sorted(x for x in entries if x.startswith("Rayon1992/Content/Motion17/") and x.endswith('.uasset'))
    check(clips,"No packaged 0.17 animation assets")
    print("PAK",len(entries),"entries. Motion17:",", ".join(PurePosixPath(p).stem for p in clips),flush=True)
    print("17R",len(ADDITIONS),"new or updated assets present",flush=True)


def run_hidden(argv,**kwargs):
    subprocess.run([str(s) for s in argv],check=True,cwd=HERE,creationflags=subprocess.CREATE_NO_WINDOW,**kwargs)


def inspect_pak():
    check(ADDITIONS<=CHANGES,"Run inventory17r.py after saving both 17R graphs. Missing "+str(sorted(ADDITIONS-CHANGES)))
    listing=HERE/'previewR-pak-list.txt'
    with listing.open('wb') as log:
        run_hidden([engine_file('Binaries/Win64/UnrealPak.exe'),STAGE/PAK,'-List','-unattended',
                    '-NoLogTimes','-abslog='+str(HERE/'previewR-pak.log')],stdout=log,stderr=subprocess.STDOUT)
    inspect_list(listing.read_text('utf8',errors='replace'))


def template(exe_size,pak_size):
    launch=(TEMPLATE/'Launch.cs').read_text('utf-8-sig')
    menu=(TEMPLATE/'Menu.cs').read_text('utf-8-sig')
    manifest=(TEMPLATE/'Launch.manifest').read_text('utf-8-sig')
    check(launch.count('__EXE_SIZE__')==launch.count('__PAK_SIZE__')==1,"Unexpected bootstrap template")
    launch=(launch.replace("0.16.0.0","0.17.0.15").replace("Playtest_016","Playtest_017_Preview")
            .replace('Игровая сборка для тестирования','0.17 (17R) · TEST')
            .replace('__EXE_SIZE__',str(exe_size)).replace('__PAK_SIZE__',str(pak_size)))
    manifest=manifest.replace('0.16.0.0','0.17.0.15')
    menu=menu.replace('ТЕСТОВАЯ СБОРКА    /    0.16','ТЕСТОВАЯ СБОРКА    /    0.17 (17R)')
    menu=menu.replace('Text="Район-1992  •  После дождя";','Text="Район-1992  •  0.17 (17R)  •  После дождя";')
    check('0.17 (17R)' in menu and '0.17 (17R)' in launch and '0.16' not in menu+launch+manifest,"Stale launcher label")
    check('Playtest_017_Preview' in launch and '"RayonSlot"+i+".sav"' in menu and
          '"SaveGames"' in menu and 'StoryVersion' in menu, "Changed save or application identity")
    check('-dx11' in launch and '--check' in launch and '0.17.0.15' in manifest,"Lost bootstrap settings")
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
    guide=guide.replace('0.17-preview  ·','0.17 (17R)  ·')
    # Retain setup, controls, save paths and credits. Replace the former
    # encounter and its hand-off instructions for this test build.
    guide=guide[:guide.index('Поищите Виктора')]+(
        'У киоска остаётся продавщица. Сцена с соседом и покупка отключены.\n'
        'Ориентируйтесь на подсказки на экране. Клавиша V меняет дистанцию\n'
        'камеры, H скрывает подсказки.\n\n')+guide[guide.index('Esc открывает меню.'):]
    guide=guide[:guide.index('ТЕСТОВАЯ ВЕРСИЯ')]+(
        'ЧТО ПРОВЕРИТЬ В 17R\n\n'
        '1. Спуститесь по лестнице, поднимите камеру, посмотрите в зеркало.\n'
        '   Проверьте дверь квартиры и переход между соседними балконами.\n'
        '2. Сядьте в машину и выйдите из неё. В салоне нажмите и удерживайте\n'
        '   сигнал. Проверьте, прерывается ли он при настройке радио и смене передачи.\n'
        '3. Подъезжая к заводу, отметьте, когда начал подниматься шлагбаум.\n'
        '   Сравните резкость вывесок и деталей КПП и АЗС в движении и у окна.\n'
        '4. Припаркуйтесь с включёнными фарами у стены цеха или зала.\n'
        '   Проверьте освещение внутри, затем осмотрите крайний верстак в цехе.\n'
        '5. Найдите в зале шкафчик Ивана № 28. Переоденьтесь, войдите на ринг,\n'
        '   подойдите к Мише и проверьте переход от ожидания к спаррингу.\n\n'
        'ОБРАТНАЯ СВЯЗЬ\n\n'
        'Если заметите ошибку, запишите место, действие и профиль графики.\n'
        'При просадке кадров укажите примерное время с начала игры.\n'
        'По возможности приложите снимок с мини-картой и журнал запуска.\n'
        'Журнал находится в Game\\Rayon1992\\Saved\\Logs.\n'
        'Сведения об использованных материалах находятся в Game\\CREDITS.md.\n')
    check('0.17 (17R)' in guide and 'TEST' in guide and 'Виктор' not in guide and 'яблок' not in guide,
          "Outdated launch guide")
    credits=(PROJECT/'CREDITS.md').read_text('utf-8-sig')
    # Scope the previous prototype's statement about its custom rig to that version.
    original="Геометрия головы и кистей персонажей адаптирована"
    if original in credits:
        credits=credits.replace(original,"Для прежней модели до 0.17 применялся следующий подход. "+original,1)
    credits += ("\n\n## Версия 0.17 (17R)\n\n"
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
        check(b"0.17 (17R)" in z.read(PREFIX+"START_RU.txt"),"Wrong build guide")
        check(b"0.17 (17R)" in z.read(GAME+"CREDITS.md"),"Wrong build credits")
        check(z.testzip() is None,"ZIP CRC failure")
        print("Verified",len(infos),"stored ZIP entries",path.stat().st_size,"bytes",flush=True)


def pack():
    check(not FINAL.exists(),"Output already exists. Keep or relocate it before creating another preview.")
    FINAL.parent.mkdir(parents=True,exist_ok=True)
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
    digest=sha(FINAL)
    FINAL.with_suffix(".zip.sha256").write_text(f"{digest}  {FINAL.name}\n",encoding="ascii")
    print(FINAL,"SHA256",digest,flush=True)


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
    check('0.17.0.15' in template(500000001,4200000001)['Launch.cs'],"Wrong file version")
    previous=WORK/"deliver16/files.txt"
    if previous.is_file():
        try:
            inspect_list(previous.read_text('utf8',errors='replace'))
        except ValueError as exc:
            check('BP_MH17' in str(exc),"Unexpected fixture failure")
        else:
            raise ValueError("Accepted old PAK listing")
    if (HERE/"current-pak-list.txt").is_file():
        last=(HERE/"current-pak-list.txt").read_text("utf8",errors="replace")
        if "/A17_BorisF.uasset" not in last and "/A17_SergeyF.uasset" not in last:
            try:inspect_list(last)
            except ValueError as exc:
                check("A17_BorisF" in str(exc) and "A17_SergeyP" in str(exc),"Unexpected fixture failure")
            else:raise ValueError("Accepted PAK listing without 17F interactions")
    print("0.17 (17R) source checks OK. No build, archive or game started.")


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
        digest=sha(FINAL)
        sidecar=FINAL.with_suffix(".zip.sha256")
        if sidecar.exists():
            check(sidecar.read_text("ascii").strip()==f"{digest}  {FINAL.name}","ZIP SHA-256 mismatch")
        print(FINAL,"SHA256",digest,flush=True)
    else:
        raise ValueError(task)

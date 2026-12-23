"""Validate shader body using the Windows DX11 SM5 reference compiler, independently of UE."""
from ctypes import *
from pathlib import Path
src=(Path(__file__).parent/'Room17F.ush').read_bytes()
stub=b'''
float3 SampleRoom17(float2 WindowUV17,float3 Face17,float3 View17,float3 Tone17) {
'''+src+b'''
}
float4 main(float4 Pos:SV_POSITION,float2 uv:TEXCOORD0,float3 n:TEXCOORD1,float3 v:TEXCOORD2,float3 c:COLOR0):SV_TARGET {
 return float4(SampleRoom17(uv,n,v,c),1.);
}
'''
dll=WinDLL("D3DCompiler_47")
obj=c_void_p();err=c_void_p()
hr=dll.D3DCompile(stub,c_size_t(len(stub)),b'Room17F',None,None,b'main',b'ps_5_0',0,0,byref(obj),byref(err))
def payload(ptr):
    table=cast(ptr,POINTER(POINTER(c_void_p))).contents
    addr=WINFUNCTYPE(c_void_p,c_void_p)(table[3])(ptr)
    n=WINFUNCTYPE(c_size_t,c_void_p)(table[4])(ptr)
    return string_at(addr,n)
if err:print(payload(err).decode('utf8'))
assert hr==0 and obj,hex(hr)
print('SHADER SM5 OK',len(payload(obj)),'bytes')
assembly=c_void_p()
raw=payload(obj)
assert dll.D3DDisassemble(raw,c_size_t(len(raw)),0,None,byref(assembly))==0
print(payload(assembly)[-155:])

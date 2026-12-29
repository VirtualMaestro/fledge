#include <windows.h>
#include <d3dcompiler.h>
#include <stdio.h>
#include <string>
int main(int c, char**v){ FILE*f=fopen(v[1],"rb"); std::string s; char b[4096]; size_t n; while((n=fread(b,1,4096,f))>0) s.append(b,n);
 ID3DBlob*o=0,*e=0,*d=0; UINT fl = c>4? atoi(v[4]) : 0; HRESULT h=D3DCompile(s.data(),s.size(),"x",0,0,v[3],v[2],fl,0,&o,&e); if(e) fprintf(stderr,"%s",(char*)e->GetBufferPointer()); if(FAILED(h)) return 1;
 D3DDisassemble(o->GetBufferPointer(),o->GetBufferSize(),0,0,&d); fwrite(d->GetBufferPointer(),1,d->GetBufferSize(),stdout); }

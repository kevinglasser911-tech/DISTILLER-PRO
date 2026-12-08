#!/usr/bin/env python3
"""Host tests for the actual HTTPS open logic and bounded JSON response cursor."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
s=(root/'online_ota.h').read_text(); ino=(root/'DISTILLER_Pro.ino').read_text()
open_fn=s[s.index('static esp_http_client_handle_t onlineOpen('):s.index('static void onlineClose(')]
code=r'''
#include <cassert>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include <atomic>
#include <stdint.h>
#include "online_array107.h"
#include "ui_stream282.h"
struct String:std::string {using std::string::string;using std::string::operator=;bool startsWith(const char* x)const{return rfind(x,0)==0;}int indexOf(char c,unsigned n)const{auto p=find(c,n);return p==npos?-1:int(p);} };
struct OnlineHeaders {String location;bool invalid=false;unsigned retry=0,reset=0;int remaining=-1;};
static OnlineHeaders onlineResponseHeaders;static int onlineHttpStatus=0,onlineJobTls115=0,onlineJobFlags115=0,onlineJobTlsEsp115=0;static bool onlinePermanentError=false;static char onlineNetError[192],onlineJobHost115[64],onlineJobTrust115[16];static const char onlineCa[]="trusted PEM";static std::atomic<bool> onlineCancel{false};
static void onlineText(char* p,size_t n,const char* s){snprintf(p,n,"%s",s);}
static bool onlineHostAllowed(const String& url){return url.startsWith("https://api.github.com/")||url.startsWith("https://github.com/")||url.startsWith("https://release-assets.githubusercontent.com/");}
static void onlineSample115(){} static bool lowMem=false;struct {unsigned getFreeHeap(){return lowMem?5000:100000;}unsigned getMaxAllocHeap(){return 40000;}} ESP;
using esp_err_t=int; constexpr int ESP_OK=0, MBEDTLS_ERR_X509_CERT_VERIFY_FAILED=-0x2700;static int onlineHeaders=0;static esp_err_t esp_crt_bundle_attach(void*){return 0;}
struct esp_http_client_config_t {const char* url=nullptr;const char* cert_pem=nullptr;int (*crt_bundle_attach)(void*)=nullptr;int timeout_ms=0,buffer_size=0,buffer_size_tx=0;bool disable_auto_redirect=false;int event_handler=0;void* user_data=nullptr;};
struct Client{String url;bool pem;OnlineHeaders* h;int code=200;};using esp_http_client_handle_t=Client*;
static unsigned created=0,cleaned=0;static bool bundleFail=false,allFail=false,redirect=false,foreign=false;static int tlsSign=1;
static Client* esp_http_client_init(esp_http_client_config_t* c){assert(bool(c->cert_pem)!=bool(c->crt_bundle_attach));++created;return new Client{c->url,bool(c->cert_pem),static_cast<OnlineHeaders*>(c->user_data)};}
static void esp_http_client_set_header(Client*,const char*,const char*){}
static int esp_http_client_open(Client* c,int){if(c->url.startsWith("https://github.com/")&&redirect){c->code=302;c->h->location=foreign?"https://evil.example/x":"https://release-assets.githubusercontent.com/asset?secret=hidden";return 0;}if(allFail||(!c->pem&&bundleFail))return 1;return 0;}
static int64_t esp_http_client_fetch_headers(Client*){return 100;}
static int esp_http_client_get_status_code(Client* c){return c->code;}
static bool esp_http_client_is_chunked_response(Client*){return false;}
static int esp_http_client_get_and_clear_last_tls_error(Client*,int* tls,int* flags){*tls=tlsSign*0x2700;*flags=0;return 0x801a;}
static const char* esp_err_to_name(int){return "ESP_ERR_HTTP_CONNECT";}
static void esp_http_client_close(Client*){}static void esp_http_client_cleanup(Client* c){++cleaned;delete c;}
'''+open_fn+r'''
int main(){int64_t len=0;auto c=onlineOpen("https://api.github.com/releases",len);assert(c&&len==100);esp_http_client_cleanup(c);
 unsigned base=created;bundleFail=true;c=onlineOpen("https://api.github.com/releases",len);assert(c&&c->pem);
#if CONFIG_MBEDTLS_CERTIFICATE_BUNDLE
 assert(created==base+2);
#else
 assert(created==base+1);
#endif
 esp_http_client_cleanup(c);bundleFail=false;
 for(int sign: {1,-1}){tlsSign=sign;allFail=true;c=onlineOpen("https://api.github.com/releases",len);assert(!c&&onlinePermanentError&&onlineHttpStatus==0&&onlineJobTls115==sign*0x2700&&strstr(onlineNetError,"api.github.com"));}allFail=false;
 redirect=true;c=onlineOpen("https://github.com/download",len);assert(c&&strcmp(onlineJobHost115,"release-assets.githubusercontent.com")==0&&onlineHttpStatus==200);esp_http_client_cleanup(c);
 allFail=true;c=onlineOpen("https://github.com/download",len);assert(!c&&onlineHttpStatus==0&&strcmp(onlineJobHost115,"release-assets.githubusercontent.com")==0&&!strstr(onlineNetError,"secret"));allFail=false;
 foreign=true;c=onlineOpen("https://github.com/download",len);assert(!c);foreign=false;redirect=false;
 lowMem=true;base=created;c=onlineOpen("https://api.github.com/releases",len);assert(!c&&onlinePermanentError&&created==base);assert(created==cleaned);
 OnlineArray107 stream(32);std::string json="[{\"body\":\""+std::string(200,'a')+"\",\"size\":10}]";for(char x:json){int r=stream.push(x);assert(r>=0);if(r==1){assert(stream.notesTruncated());assert(strstr(stream.object(),"\"body\":\"\""));assert(strstr(stream.object(),"\"size\":10"));}}assert(stream.done());
 // Actual shared transport cursor; a blocked client never triggers a retry loop.
 uint8_t head[]={1,2,3},body[]={4,5,6,7};UiStreamCursor282 cur;cur.begin(1);std::vector<uint8_t> out;int calls=0;
 for(unsigned t=1;t<100;t++){int before=calls;int r=cur.tick(t,head,3,body,4,[&](const uint8_t* p,size_t){++calls;if(calls%2==0)return 0;out.push_back(*p);return 1;});assert(calls-before==1);if(r==1)break;assert(r==0);}assert((out==std::vector<uint8_t>{1,2,3,4,5,6,7}));
 puts("PASS: TLS policy, positive/negative 0x2700, redirect attribution, no untrusted fallback, low RAM, description cap, bounded JSON writes");}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'test.cpp';p.write_text(code);exe=Path(d)/'test'
 for bundle in (0,1):
  subprocess.run(['g++','-std=c++14','-DCONFIG_MBEDTLS_CERTIFICATE_BUNDLE='+str(bundle),'-I',str(root),str(p),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
assert 'jsonStatus115(false)' in ino and 'jsonStatus115(true)' in ino
assert 'jsonQueue115(std::move(j),code)' in s and 't.json?reinterpret_cast' in ino
assert 'onlineLastJobHttp115=onlineHttpStatus' in s and 'onlineLastHost115' in s
assert 'setInsecure(' not in s and 'skip_cert_common_name_check' not in s
assert 'esp_ota_set_boot_partition' in s and 'esp_ota_end' in s and 'onlineJobRelease.sha' in s
print('PASS: source wiring and existing OTA verification retained')

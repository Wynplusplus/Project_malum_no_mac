"""Cross-compile Malum's macOS helpers on Linux with clang + ld64.lld: hand-written declarations, no Apple SDK."""
import subprocess, sys
from pathlib import Path
T = Path('/p/tools'); S = T/'src/sdk'; R = Path('/p/ProjectMalum')
def w(p, s): p = S/p; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(s)
def tbd(name, install, syms):
    w(name, "--- !tapi-tbd\ntbd-version: 4\ntargets: [ x86_64-macos, arm64-macos ]\ninstall-name: '%s'\nexports:\n  - targets: [ x86_64-macos, arm64-macos ]\n    symbols: [ %s ]\n...\n" % (install, ', '.join("'%s'" % s for s in syms)))
FW = '/System/Library/Frameworks/%s.framework/Versions/A/%s'
tbd('libSystem.tbd', '/usr/lib/libSystem.B.dylib', '_dlopen _dlsym _dlerror _printf _strcmp _mach_task_self_ _snprintf _fopen _fclose _fgets _fputs _alarm _usleep _execv _atoi _sysctlbyname dyld_stub_binder ___stack_chk_fail ___stack_chk_guard _bzero _memset _memcpy _puts _putchar'.split())
tbd('CoreFoundation.tbd', FW % (('CoreFoundation',)*2), '_CFPreferencesCopyValue _CFGetTypeID _CFDictionaryGetTypeID _CFDictionaryGetValue _CFNumberGetTypeID _CFNumberGetValue _CFDictionaryApplyFunction _CFUUIDCreateString _kCFPreferencesAnyUser _kCFPreferencesCurrentHost ___CFConstantStringClassReference'.split())
tbd('CoreGraphics.tbd', FW % (('CoreGraphics',)*2), ['_CGGetOnlineDisplayList'])
tbd('ColorSync.tbd', FW % (('ColorSync',)*2), ['_CGDisplayCreateUUIDFromDisplayID'])
w('inc/stdio.h', 'typedef struct __sFILE FILE; typedef __SIZE_TYPE__ size_t;\nint printf(const char*,...); int snprintf(char*,size_t,const char*,...); FILE*fopen(const char*,const char*); int fclose(FILE*); char*fgets(char*,int,FILE*); int fputs(const char*,FILE*);\n#define NULL ((void*)0)\n')
w('inc/stdlib.h', 'int atoi(const char*);\n'); w('inc/string.h', 'int strcmp(const char*,const char*);\n')
w('inc/dlfcn.h', '#define RTLD_NOW 2\nvoid*dlopen(const char*,int); void*dlsym(void*,const char*);\n')
w('inc/sys/sysctl.h', 'int sysctlbyname(const char*,void*,__SIZE_TYPE__*,void*,__SIZE_TYPE__);\n')
w('inc/unistd.h', 'unsigned alarm(unsigned); int usleep(unsigned); int execv(const char*,char*const*);\n')
w('inc/CoreFoundation/CoreFoundation.h', '''#pragma once
#include <stdint.h>
typedef const void*CFTypeRef; typedef const struct __CFDictionary*CFDictionaryRef; typedef const struct __CFString*CFStringRef; typedef const struct __CFUUID*CFUUIDRef; typedef const struct __CFNumber*CFNumberRef;
typedef unsigned long CFTypeID; typedef long CFIndex; typedef CFIndex CFNumberType; typedef const struct __CFAllocator*CFAllocatorRef; typedef unsigned char Boolean;
#define CFSTR(s) ((CFStringRef)__builtin___CFStringMakeConstantString("" s ""))
enum { kCFNumberDoubleType = 13 };
extern const CFStringRef kCFPreferencesAnyUser, kCFPreferencesCurrentHost;
CFTypeRef CFPreferencesCopyValue(CFStringRef,CFStringRef,CFStringRef,CFStringRef); CFTypeID CFGetTypeID(CFTypeRef); CFTypeID CFDictionaryGetTypeID(void); CFTypeID CFNumberGetTypeID(void);
const void*CFDictionaryGetValue(CFDictionaryRef,const void*); Boolean CFNumberGetValue(CFNumberRef,CFNumberType,void*);
void CFDictionaryApplyFunction(CFDictionaryRef,void(*)(const void*,const void*,void*),void*); CFStringRef CFUUIDCreateString(CFAllocatorRef,CFUUIDRef);
''')
w('inc/CoreGraphics/CoreGraphics.h', '#pragma once\n#include <stdint.h>\ntypedef uint32_t CGDirectDisplayID; typedef int32_t CGError; CGError CGGetOnlineDisplayList(uint32_t,CGDirectDisplayID*,uint32_t*);\n')
w('inc/ColorSync/ColorSync.h', '#include <CoreFoundation/CoreFoundation.h>\n#include <stdint.h>\nCFUUIDRef CGDisplayCreateUUIDFromDisplayID(uint32_t);\n')
def build(src, out, arch, minos, libs, *flags):
    o = T/(out+'.o')
    subprocess.run(['clang', f'--target={arch}-apple-macos{minos}', '-O2', *flags, '-ffreestanding', '-isystem', S/'inc', '-c', src, '-o', o], check=True)
    subprocess.run(['ld64.lld', '-arch', arch, '-platform_version', 'macos', minos, minos, '-adhoc_codesign', '-o', T/out, o, *[S/l for l in ('libSystem.tbd', *libs)]], check=True)
    o.unlink()
grow, keep = R/'malum-xlate/apfs_grow.c', R/'scripts/malum-display-keep.c'
build(grow, 'apfs_grow.x86_64', 'x86_64', '13.0', [])
build(grow, 'apfs_grow', 'arm64', '27.0', [])
build(keep, 'malum-display-keep', 'arm64', '27.0', ['CoreFoundation.tbd', 'CoreGraphics.tbd', 'ColorSync.tbd'], '-Wall', '-Wextra', '-Werror')

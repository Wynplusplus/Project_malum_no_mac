"""type.py TEXT : type a line into the VM through QEMU's monitor, then Return."""
import os, socket, sys, time
M = {' ':'spc','-':'minus','=':'equal','/':'slash','.':'dot',',':'comma',';':'semicolon',"'":'apostrophe','\\':'backslash','[':'bracket_left',']':'bracket_right','`':'grave_accent'}
S = {'_':'minus','+':'equal','?':'slash','>':'dot','<':'comma',':':'semicolon','"':'apostrophe','|':'backslash','{':'bracket_left','}':'bracket_right','~':'grave_accent',**dict(zip('!@#$%^&*()','1234567890'))}
s = socket.socket(socket.AF_UNIX); s.connect(f'/p/vm/{os.environ["VM"]}-mon.sock')
for c in sys.argv[1] + '\n':
    k = 'ret' if c == '\n' else 'shift-' + S[c] if c in S else M[c] if c in M else 'shift-' + c.lower() if c.isupper() else c
    s.sendall(f'sendkey {k} 20\n'.encode()); time.sleep(0.05); s.setblocking(False)
    try: s.recv(65536)
    except BlockingIOError: pass
    s.setblocking(True)
time.sleep(0.3)

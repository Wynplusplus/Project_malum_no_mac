import importlib.util as u, os
os.get_terminal_size = lambda *a: os.terminal_size((80, 24))
s = u.spec_from_file_location('f', 'vm/OSX-KVM/fetch-macOS-v2.py'); m = u.module_from_spec(s); s.loader.exec_module(m)
m.verify_image('vm/OSX-KVM/BaseSystem.dmg', 'vm/OSX-KVM/BaseSystem.chunklist')
print('VERIFIED OK')

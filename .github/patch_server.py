import io, re, sys

srv, key, api = sys.argv[1], sys.argv[2], sys.argv[3]

# 1) 内置自建服务器地址与公钥
p = 'libs/hbb_common/src/config.rs'
t = io.open(p, encoding='utf-8').read()
t2 = re.sub(r'pub const RENDEZVOUS_SERVERS: &\[&str\] = &\[[^\]]*\];', 'pub const RENDEZVOUS_SERVERS: &[&str] = &["%s"];' % srv, t, count=1)
t2 = re.sub(r'pub const RS_PUB_KEY: &str = "[^"]*";', 'pub const RS_PUB_KEY: &str = "%s";' % key, t2, count=1)
assert t2 != t, 'config.rs pattern not found'
assert 'map_or(false, |x| x == ("incoming"))' in t2, 'incoming-only pattern not found'

# 2) SOS: 只做被控端，不发起远程协助
t2 = t2.replace('.map_or(false, |x| x == ("incoming"))', '.map_or(true, |x| x == ("incoming"))', 1)
assert 'map_or(true, |x| x == ("incoming"))' in t2, 'incoming-only patch failed'
io.open(p, 'w', encoding='utf-8', newline='\n').write(t2)

# 3) 自建 API 面板地址 + 隐藏服务器设置项
q = 'src/common.rs'
c = io.open(q, encoding='utf-8').read()
c2 = c.replace('"https://admin.rustdesk.com".to_owned()', '"%s".to_owned()' % api, 1)
assert c2 != c, 'common.rs pattern not found'

old_fn = 'pub fn get_builtin_option(key: &str) -> String {\n    config::BUILTIN_SETTINGS'
new_fn = 'pub fn get_builtin_option(key: &str) -> String {\n    if key == "hide-server-settings" {\n        return "Y".to_owned();\n    }\n    config::BUILTIN_SETTINGS'
c3 = c2.replace(old_fn, new_fn, 1)
assert c3 != c2, 'get_builtin_option pattern not found'
io.open(q, 'w', encoding='utf-8', newline='\n').write(c3)

# 4) SOS: 设置里隐藏“网络/服务器地址”页
page = 'flutter/lib/desktop/pages/desktop_setting_page.dart'
d = io.open(page, encoding='utf-8').read()
d2, n = re.subn(r'^(\s*)SettingsTabKey\.network,$', r'\1if (!bind.isIncomingOnly()) SettingsTabKey.network,', d, count=1, flags=re.M)
assert n == 1, 'network settings tab pattern not found'
io.open(page, 'w', encoding='utf-8', newline='\n').write(d2)

print('patched:', srv, api, '| incoming-only=on | hide-server-settings=Y | network-tab hidden')

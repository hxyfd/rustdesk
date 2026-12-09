import io, re, sys
srv, key, api = sys.argv[1], sys.argv[2], sys.argv[3]
p = 'libs/hbb_common/src/config.rs'
t = io.open(p, encoding='utf-8').read()
t2 = re.sub(r'pub const RENDEZVOUS_SERVERS: &\[&str\] = &\[[^\]]*\];', 'pub const RENDEZVOUS_SERVERS: &[&str] = &["%s"];' % srv, t, count=1)
t2 = re.sub(r'pub const RS_PUB_KEY: &str = "[^"]*";', 'pub const RS_PUB_KEY: &str = "%s";' % key, t2, count=1)
assert t2 != t, 'config.rs pattern not found'
io.open(p, 'w', encoding='utf-8', newline='\n').write(t2)
q = 'src/common.rs'
c = io.open(q, encoding='utf-8').read()
c2 = c.replace('"https://admin.rustdesk.com".to_owned()', '"%s".to_owned()' % api, 1)
assert c2 != c, 'common.rs pattern not found'
io.open(q, 'w', encoding='utf-8', newline='\n').write(c2)
print('patched:', srv, api)

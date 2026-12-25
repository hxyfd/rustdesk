#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# RustDesk 1.5.5 内置服务器 / 定制选项补丁脚本
# 用法: python patch_server.py <srv> <key> <api> <build_type> [preset_password]
#   build_type: user = 完整双向用户端 ; sos = 仅被控 Incoming Only
#   preset_password: 仅 sos 使用，出厂预设固定永久密码（明文，salt 留空走 legacy 通道）
import io, re, sys

srv, key, api, build_type = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
preset = sys.argv[5] if len(sys.argv) > 5 else ""
assert build_type in ('user', 'sos'), 'build_type must be user|sos'
if build_type == 'sos':
    assert preset, 'preset_password required for sos build'

# ---------- 1) 子模块 config.rs：内置服务器地址 + 公钥 ----------
p = 'libs/hbb_common/src/config.rs'
t = io.open(p, encoding='utf-8').read()

t2 = re.sub(
    r'pub const RENDEZVOUS_SERVERS: &\[&str\] = &\[[^\]]*\];',
    'pub const RENDEZVOUS_SERVERS: &[&str] = &["%s"];' % srv, t, count=1)
t2 = re.sub(
    r'pub const RS_PUB_KEY: &str = "[^"]*";',
    'pub const RS_PUB_KEY: &str = "%s";' % key, t2, count=1)
assert t2 != t, 'config.rs RENDEZVOUS_SERVERS / RS_PUB_KEY pattern not found'

# ---------- 2) SOS：仅被控，不能主动发起远程 ----------
if build_type == 'sos':
    old_io = '.map_or(false, |x| x == ("incoming"))'
    new_io = '.map_or(true, |x| x == ("incoming"))'
    assert old_io in t2, 'incoming-only pattern not found'
    t2 = t2.replace(old_io, new_io, 1)

io.open(p, 'w', encoding='utf-8', newline='\n').write(t2)

# ---------- 3) 主仓库 common.rs：API 回退地址 + 隐藏服务器/网络设置 ----------
q = 'src/common.rs'
c = io.open(q, encoding='utf-8').read()

c2 = c.replace('"https://admin.rustdesk.com".to_owned()',
               '"%s".to_owned()' % api, 1)
assert c2 != c, 'common.rs admin.rustdesk.com fallback not found'

hide_keys = ('hide-server-settings', 'hide-proxy-settings',
             'hide-websocket-settings', 'hide-network-settings')
old_fn = ('pub fn get_builtin_option(key: &str) -> String {\n'
          '    config::BUILTIN_SETTINGS')
injected = ('pub fn get_builtin_option(key: &str) -> String {\n'
            '    if %s.contains(&key) {\n'
            '        return "Y".to_owned();\n'
            '    }\n'
            '    config::BUILTIN_SETTINGS'
            % ('["' + '","'.join(hide_keys) + '"]',))
c3 = c2.replace(old_fn, injected, 1)
assert c3 != c2, 'common.rs get_builtin_option pattern not found'

# ---------- 4) SOS：出厂预设固定永久密码 + 禁止被控端改密码 ----------
if build_type == 'sos':
    pwd = preset.replace('\\', '\\\\').replace('"', '\\"')
    anchor = 'pub fn load_custom_client() {\n'
    assert anchor in c3, 'common.rs load_custom_client pattern not found'
    inject = (
        'pub fn load_custom_client() {\n'
        '    config::HARD_SETTINGS.write().unwrap().insert(\n'
        '        "password".to_owned(),\n'
        '        "%s".to_owned(),\n'
        '    );\n'
        '    config::BUILTIN_SETTINGS.write().unwrap().insert(\n'
        '        "disable-change-permanent-password".to_owned(),\n'
        '        "Y".to_owned(),\n'
        '    );\n'
    ) % pwd
    c4 = c3.replace(anchor, inject, 1)
    assert c4 != c3, 'common.rs preset password injection failed'
    c3 = c4

io.open(q, 'w', encoding='utf-8', newline='\n').write(c3)

print('patched [%s]: srv=%s api=%s | hide-network/server/proxy/ws=Y | incoming-only=%s | preset-password=%s'
      % (build_type, srv, api,
         'on' if build_type == 'sos' else 'off',
         'set' if build_type == 'sos' else 'n/a'))

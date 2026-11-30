#!/usr/bin/env python3
"""Tradução PT-BR (fã) para Pokémon Battle Advanced — aplica no jogo que você já tem.

Uso:  python aplicar.py "<pasta do jogo>"
Cria a pasta "<pasta do jogo>-PTBR" com o jogo traduzido. O jogo original não é alterado.
Funciona no Linux e no Windows. Precisa de Python 3.14+ (ou do pacote 'zstandard').
"""
import hashlib, json, os, re, shutil, struct, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
# versões testadas (SHA-256 do .pck original); outras podem funcionar, mas com textos faltando
CONHECIDOS = {'ad34adbe2e8ea337517d012eb7f8158ce9bc70f74ae38819ae4045273ffbbcb0': '0.6.2a (Windows e Linux)'}

# ---------- zstd (só para LER; os arquivos novos são gravados sem compressão) ----------
try:
    from compression import zstd as _z          # Python 3.14+
    def unzstd(b, n=None): return _z.decompress(b)
except ImportError:
    try:
        import zstandard as _zs
        def unzstd(b, n=None): return _zs.ZstdDecompressor().decompress(b, max_output_size=n or 0)
    except ImportError:
        sys.exit("Falta suporte a zstd. Instale o Python 3.14+ ou rode:  python -m pip install zstandard")

# ---------- .pck ----------
def ler_pck(path):
    f = open(path, 'rb')
    magic, ver, maj, mi, pa, flags, base, diroff = struct.unpack('<4s5IQQ', f.read(40))
    if magic != b'GDPC' or flags & 1: sys.exit('Arquivo .pck não reconhecido (ou criptografado).')
    f.seek(diroff); n, = struct.unpack('<I', f.read(4)); ents = []
    for _ in range(n):
        l, = struct.unpack('<I', f.read(4)); p = f.read(l).rstrip(b'\0').decode()
        off, size = struct.unpack('<QQ', f.read(16)); f.read(16); fl, = struct.unpack('<I', f.read(4))
        ents.append((p, off + base, size, fl))
    return f, base, ents

# ---------- scripts compilados (.gdc, formato 101) ----------
def _str(d, p):
    n, = struct.unpack_from('<I', d, p); return d[p+4:p+4+n].decode('utf-8'), p + 4 + n + (-n % 4)
def gdc_ler(b):
    if b[:4] != b'GDSC' or struct.unpack_from('<I', b, 4)[0] != 101: return None
    n, = struct.unpack_from('<I', b, 8); d = unzstd(b[12:], n) if n else b[12:]
    nid, nc = struct.unpack_from('<II', d, 0); p = 16; ids = []
    for _ in range(nid):
        k, = struct.unpack_from('<I', d, p); ids.append(''.join(chr(x ^ 0xB6) for x in d[p+4:p+4+4*k:4])); p += 4 + 4 * k
    ini = p; cs = []
    for _ in range(nc):
        h, = struct.unpack_from('<I', d, p); t, big = h & 0xFFFF, h >> 16 & 1; q = p + 4; s = None
        if t == 1: q += 4
        elif t in (2, 3): q += 8 if big else 4
        elif t in (4, 21): s, q = _str(d, q)
        elif t == 22:
            nn, ns, _ = struct.unpack_from('<III', d, q); q += 12
            for _ in range((nn & 0x7FFFFFFF) + ns): _, q = _str(d, q)
        elif t != 0: raise ValueError(t)
        cs.append((p, q, t, s)); p = q
    nl, nt = struct.unpack_from('<I', d, 8)[0], struct.unpack_from('<I', d, 12)[0]; q = p + nl * 16; toks = []
    for _ in range(nt):
        if d[q] & 0x80: v, = struct.unpack_from('<I', d, q); q += 4
        else: v = d[q]; q += 1
        q += 4; toks.append((v & 0x7F, v >> 8))
    return d, ini, p, cs, ids, toks
def gdc_gravar(d, ini, fim, cs, novos):
    out = bytearray(d[:ini])
    for i, (p, q, t, s) in enumerate(cs):
        if i in novos:
            e = novos[i].encode(); out += struct.pack('<II', 4, len(e)) + e + b'\0' * (-len(e) % 4)
        else: out += d[p:q]
    out += d[fim:]
    return b'GDSC' + struct.pack('<II', 101, 0) + bytes(out)   # 0 = sem compressão

# textos que o código compara ou usa como chave: nunca traduzir
KEYFN = {'get', 'has', 'erase', 'find', 'set', 'get_node', 'get_node_or_null', 'has_node', 'has_method', 'call', 'emit_signal',
         'connect', 'is_in_group', 'add_to_group', 'get_meta', 'set_meta', 'has_meta', 'load', 'preload', 'play', 'get_setting',
         'set_value', 'get_value', 'has_section_key', 'is_action_pressed', 'is_action_just_pressed', 'is_action_just_released',
         'get_action_strength', 'get_animation', 'has_animation', 'tween_property', 'set_shader_parameter', 'find_child',
         'find_children', 'get_nodes_in_group', 'get_first_node_in_group', 'begins_with', 'ends_with', 'has_signal'}
def protegidos(cs, ids, toks):
    out = set()
    for i, (ty, ix) in enumerate(toks):
        if ty != 3 or cs[ix][2] != 4: continue
        pv, pv2 = (toks[i-1] if i else (None, 0)), (toks[i-2] if i > 1 else (None, 0)); nx = toks[i+1] if i + 1 < len(toks) else (None, 0)
        if pv[0] in (8, 9) or nx[0] in (8, 9, 61, 84) or (pv[0] == 73 and pv2[0] in (2, 74, 78)) \
           or (pv[0] == 77 and pv2[0] == 2 and ids[pv2[1]] in KEYFN):
            out.add(cs[ix][3])
    return out

# ---------- recursos binários (.scn/.res) ----------
RUN = re.compile(rb'[^\x00]{2,4000}\x00')
def _u(b, p): n, = struct.unpack_from('<I', b, p); return p + 4 + n
def rsrc_ler(raw):
    if raw[:4] == b'RSRC': return raw
    if raw[:4] != b'RSCC': return None
    mode, bs, total = struct.unpack_from('<3I', raw, 4)
    if mode != 2: return None
    nb = total // bs + 1; sizes = struct.unpack_from(f'<{nb}I', raw, 16); p = 16 + 4 * nb; out = bytearray()
    for i, s in enumerate(sizes): out += unzstd(raw[p:p+s], min(bs, total - i * bs)); p += s
    return b'RSRC' + bytes(out)
def rsrc_patch(b, tr, curtos):
    be, r64, maj = struct.unpack_from('<3I', b, 4)
    if be or maj != 4: return None
    p = _u(b, 24) + 8; flags, = struct.unpack_from('<I', b, p); p += 12
    if flags & 4: p = _u(b, p)
    p += 44; n, = struct.unpack_from('<I', b, p); p += 4
    for _ in range(n): p = _u(b, p)
    n, = struct.unpack_from('<I', b, p); p += 4
    for _ in range(n):
        p = _u(b, _u(b, p))
        if flags & 2: p += 8
    n, = struct.unpack_from('<I', b, p); p += 4; tab = []
    for _ in range(n): p = _u(b, p); tab.append(p); p += 8
    reps = []
    for m in RUN.finditer(b, p + 4):
        s = m.group()[:-1]; i = m.start()
        if struct.unpack_from('<I', b, i - 4)[0] != len(s) + 1: continue
        novo = tr.get(s) or (curtos.get(s) if struct.unpack_from('<I', b, i - 8)[0] == 5 else None)
        if novo: reps.append((i - 4, len(s) + 5, struct.pack('<I', len(novo) + 1) + novo + b'\0'))
    if not reps: return None
    out = bytearray(); last = 0
    for pos, ln, nv in reps: out += b[last:pos] + nv; last = pos + ln
    out += b[last:]
    for t in tab:
        old, = struct.unpack_from('<Q', b, t)
        struct.pack_into('<Q', out, t, old + sum(len(nv) - ln for pos, ln, nv in reps if pos < old))
    return bytes(out)

# ---------- JSON de dados ----------
SKIPF = ('move_fx.json', 'analytics.json', 'ai_brains.json', 'pmd_anims.json', 'sprite_metrics.json', 'credits.json', 'net.json')
SKIPK = {'_doc', '_source', 'note', 'learnset_note', 'commands', 'notes', 'comment', 'name', 'id', 'item'}
frase = lambda k: len(k.split()) >= 3 or k.rstrip()[-1:] in '.!?…'
# golpes/habilidades: só as descrições (nomes ficam em inglês)
ESTRITO = {'data/moves.json': {'desc'}, 'data/abilities.json': {'desc'}, 'data/wiki/moves.json': {'effect', 'short_effect'}}
def json_walk(o, campos, tr, k=None, estrito=False):
    if isinstance(o, str): return tr.get(o, o) if k in campos or (not estrito and k not in SKIPK and frase(o)) else o
    if isinstance(o, dict): return {kk: json_walk(v, campos, tr, kk, estrito) for kk, v in o.items()}
    if isinstance(o, list): return [json_walk(v, campos, tr, k, estrito) for v in o]
    return o

def main():
    if len(sys.argv) < 2: sys.exit('Uso: python aplicar.py "<pasta do jogo>"')
    jogo = os.path.abspath(sys.argv[1].strip('"'))
    pcks = [f for f in os.listdir(jogo) if f.endswith('.pck')] if os.path.isdir(jogo) else []
    if len(pcks) != 1: sys.exit(f'Não achei um único arquivo .pck em: {jogo}')
    pck = os.path.join(jogo, pcks[0])
    print('Conferindo a versão do jogo...')
    h = hashlib.sha256()
    with open(pck, 'rb') as fh:
        for bloco in iter(lambda: fh.read(1 << 20), b''): h.update(bloco)
    versao = CONHECIDOS.get(h.hexdigest())
    if versao: print(f'Versão reconhecida: {versao}')
    else:
        print('AVISO: esta versão do jogo não foi testada com a tradução (esperado: 0.6.2a).\n'
              'Pode funcionar, mas textos novos ficam em inglês e algo pode quebrar.')
        if '--forcar' not in sys.argv and input('Continuar mesmo assim? (s/N) ').strip().lower() not in ('s', 'sim'):
            sys.exit('Cancelado.')
    if os.path.basename(jogo.rstrip('/\\')).endswith('-PTBR'): sys.exit('Escolha a pasta do jogo ORIGINAL, não a "-PTBR".')
    destino = jogo.rstrip('/\\') + '-PTBR'
    man = os.path.join(AQUI, 'manifesto.json')
    if os.path.exists(man):
        for nome, esperado in json.load(open(man, encoding='utf-8')).items():
            caminho = os.path.join(AQUI, nome)
            if not os.path.exists(caminho) or hashlib.sha256(open(caminho, 'rb').read()).hexdigest() != esperado:
                sys.exit(f'Arquivo do pacote faltando ou corrompido: {nome}. Baixe o pacote de novo.')
    tr = json.load(open(os.path.join(AQUI, 'pt_BR.json'), encoding='utf-8'))
    campos = {k: set(v) for k, v in json.load(open(os.path.join(AQUI, 'campos.json'), encoding='utf-8')).items()}
    ctx_path = os.path.join(AQUI, 'contexto.json')
    ctx = json.load(open(ctx_path, encoding='utf-8')) if os.path.exists(ctx_path) else {}
    curtos_extra = json.load(open(os.path.join(AQUI, 'curtos.json'), encoding='utf-8'))
    PH = re.compile(r'%[-+0-9.]*[sdfxi%]|\[[^\]]*\]|\{[A-Z_]+\}|\\p')
    tr = {k: v for k, v in tr.items() if v != k and PH.findall(k) == PH.findall(v) and k.count('\n') == v.count('\n')}

    print('Lendo o jogo...'); f, base, ents = ler_pck(pck)
    ler = lambda e: (f.seek(e[1]), f.read(e[2]))[1]
    # 1ª passada: textos protegidos de todos os scripts
    prot = set(); gdcs = {}
    for e in ents:
        if e[0].endswith('.gdc'):
            r = gdc_ler(ler(e))
            if r: gdcs[e[0]] = r; prot |= protegidos(r[3], r[4], r[5])
    tr = {k: v for k, v in tr.items() if k not in prot}
    assets = {p.split('.')[0].lower() for e in ents for p in e[0].replace('res://', '').split('/')}
    trb = {k.encode(): v.encode() for k, v in tr.items() if frase(k)}
    curtos = {k.encode(): v.encode() for k, v in {**tr, **curtos_extra}.items()
              if not frase(k) and k not in prot and not {k.lower(), k.lower().replace(' ', '_'), k.replace(' ', '').lower()} & assets}

    print(f'Criando {destino} ...'); os.makedirs(destino, exist_ok=True)
    for nome in os.listdir(jogo):
        if nome == pcks[0]: continue
        s = os.path.join(jogo, nome)
        if os.path.isfile(s): shutil.copy2(s, os.path.join(destino, nome))
    out = open(os.path.join(destino, pcks[0]) + '.tmp', 'wb')
    f.seek(0); out.write(f.read(base)); novos_ents = []; mud = 0
    for i, e in enumerate(ents):
        path = e[0].replace('res://', ''); data = None
        if e[0] in gdcs:
            d, ini, fim, cs, ids, toks = gdcs[e[0]]
            local = {**tr, **{k: v for k, v in ctx.get(path, {}).items() if k not in prot}}  # tradução específica do arquivo vence
            nv = {j: local[s] for j, (p, q, t, s) in enumerate(cs) if t == 4 and s in local}
            if nv and not path.startswith('addons/'): data = gdc_gravar(d, ini, fim, cs, nv)
        elif path.startswith('data/') and path.endswith('.json') and not path.startswith('data/encounters/') \
                and not path.endswith(SKIPF):
            try:
                o = json.loads(ler(e))
                o2 = json_walk(o, ESTRITO[path], tr, estrito=True) if path in ESTRITO else json_walk(o, campos.get(path.split('/')[1], set()), tr)
                if o2 != o: data = json.dumps(o2, ensure_ascii=False, indent='\t').encode()
            except ValueError: pass
        elif path.startswith('.godot/') and path.endswith(('.scn', '.res')):
            b = rsrc_ler(ler(e))
            if b: data = rsrc_patch(b, trb, curtos)  # gravado sem compressão (RSRC), o jogo aceita
        if data is None: data = ler(e)
        else: mud += 1
        off = out.tell() - base; out.write(data); out.write(b'\0' * (-len(data) % 32))
        novos_ents.append((e[0], off, len(data), hashlib.md5(data).digest(), e[3]))
        if i % 2000 == 0: print(f'  {i}/{len(ents)}')
    diroff = out.tell(); out.write(struct.pack('<I', len(novos_ents)))
    for p, off, size, md5, fl in novos_ents:
        b = p.encode(); b += b'\0' * (-len(b) % 4)
        out.write(struct.pack('<I', len(b)) + b + struct.pack('<QQ', off, size) + md5 + struct.pack('<I', fl))
    out.seek(32); out.write(struct.pack('<Q', diroff)); out.close()
    print('Verificando o resultado...')
    novo = os.path.join(destino, pcks[0]) + '.tmp'
    g, gbase, gents = ler_pck(novo)
    esperado = {p: (sz, md5) for p, off, sz, md5, fl in novos_ents}
    if len(gents) != len(ents): os.remove(novo); sys.exit('Falha na verificação: índice do arquivo novo incompleto.')
    for p, off, sz, fl in gents:
        g.seek(off); dados = g.read(sz)
        if (len(dados), hashlib.md5(dados).digest()) != esperado[p]: g.close(); os.remove(novo); sys.exit(f'Falha na verificação: {p}')
        if p.endswith('.gdc') and dados[8:12] == b'\0\0\0\0': gdc_ler(dados)  # script traduzido precisa continuar legível
    g.close()
    os.replace(os.path.join(destino, pcks[0]) + '.tmp', os.path.join(destino, pcks[0]))
    print(f'Pronto! {mud} arquivos traduzidos.\nJogue pela pasta: {destino}\n'
          'O save é o mesmo do jogo original — não abra os dois ao mesmo tempo.')

if __name__ == '__main__':
    main()

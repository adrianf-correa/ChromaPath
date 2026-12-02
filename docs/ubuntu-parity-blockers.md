# Ubuntu: somente os dois bloqueios de paridade — 14/10/2026

## Checkpoint atual — roteiro anterior abaixo é histórico

Pré-requisitos adicionais concluídos pelo usuário: Rust 1.92 separado,
helpers APT e cargo-c 0.10.10 executado no Ubuntu. Não repetir comandos
de instalação ou preflight anteriores. Fontes nativas e 350 crates agora
estão em kit OFFLINE separado, com hashes. Seguir exclusivamente
docs/ubuntu-native-alignment.md e executar SOMENTE prepare.sh; devolver
prepare-report.json do scratch privado antes da build pesada. O launcher
condicional exige revisão das flags de diagnóstico nightly omitidos pelo
Rust estável. Nenhum bundle novo foi compilado/ativado; AOM e EOL atuais
permanecem intactos e a decisão de paridade A/B/C continua pendente.

Auditoria do novo ZIP: 400 entries/399 arquivos hash-verificados, 5 scripts
Python parseados, Bash sintaxe válida e execução do draft sem revisão
recusada antes de qualquer ação. ZIP original SHA preservado; 22 fontes
src/api protegidas permanecem byte-exact. São checks Windows de preparo,
não execução Linux ou aprovação do oracle.

Este suplemento NÃO prepara/reinstala Ubuntu, Python, Node ou Rust. Não é um
renderer compilado nem uma ativação de produção. O ZIP original e seu snapshot
de 282 arquivos continuam intactos. Toda execução Ubuntu continua manual.

## 1. Qual biblioteca divergiu e por quê

| Camada | Windows congelado | Ubuntu recebido |
| --- | --- | --- |
| Node | 24.14.1 | 24.14.1 |
| Sharp | 0.35.4 | 0.35.4 |
| Artefato nativo selecionado pelo npm | @img/sharp-win32-x64@0.35.4 | @img/sharp-linux-x64@0.35.4 |
| Bundle Linux transitivo | não é esse pacote Linux | @img/sharp-libvips-linux-x64@1.3.3 |
| libvips | 8.18.6 | 8.18.6 |
| libaom (AV1) | **3.14.1** | **3.15.0** |
| librsvg | 2.62.91 | 2.62.91 |

A divergência é **libaom**, não uma wheel Python. As dependências opcionais de
Sharp selecionam binários diferentes por sistema operacional. O lock de Sharp
0.35.4 não garante identidade de cada biblioteca interna dos dois binários.
Metadados npm fixados e sharp.versions confirmam isso; não há evidência de
atualização manual errada feita pelo usuário na VM.

O ELF libvips-cpp.so.8.18.6 do pacote Linux liga AOM estaticamente. Instalar
libaom-dev via apt ou construir apenas libaom.a **não substitui** a cópia usada
por Sharp. Pacotes Linux 1.3.2/1.3.1 não servem como substituição fiel: mudam
também outras bibliotecas congeladas. Não foram instalados.

Origem confirmada:

- [Metadados Sharp 0.35.4](https://registry.npmjs.org/sharp/0.35.4).
- [Binário Windows](https://registry.npmjs.org/@img/sharp-win32-x64/0.35.4).
- [Binário Linux](https://registry.npmjs.org/@img/sharp-linux-x64/0.35.4).
- [Bundle libvips Linux 1.3.3](https://registry.npmjs.org/@img/sharp-libvips-linux-x64/1.3.3).
- [Receita fixada pelo gitHead do bundle](https://github.com/lovell/sharp-libvips/blob/6e5971d333377743163edc3ad9e5d0b897abcbc9/build/posix.sh).

Não atualizar Windows, alterar provenance.json ou suprimir a chave aom.
O requisito continua sendo igualdade do dicionário completo de 29 versões.

## 2. Viabilidade da versão exata e novo requisito descoberto

O tarball oficial libaom-3.14.1.tar.gz foi obtido e inspecionado somente em
memória no Windows: 6.368.868 bytes, SHA-256
`44bf90dbd23e734d50e70a8c41c285193922938bd0d3bc2ee56764d181d55ef5`.
O README admite Linux/Unix, CMake, C/C++, Perl e NASM para x86. Há suporte de
fonte; **isso não é uma compilação Linux executada nem prova de pixels iguais**.
Não foi encontrado, entre os bundles oficiais examinados, um binário Linux
que já tenha TODAS as versões congeladas corretas.

A estratégia mínima é reconstruir o bundle nativo pela receita fixada,
mudando somente a entrada VERSION_AOM para 3.14.1, mantendo todas as demais
versões/recursos/patches do renderer. A integração seria em diretório novo,
sem tocar no runtime existente; só então se verificariam versões e pixels.

**Não começar essa build agora.** Há um requisito concreto que antes não havia
sido verificado: o Cargo.toml do tarball congelado librsvg-2.62.91 exige Rust
**>=1.92.0**. Seu Meson exige cargo-cbuild **>=0.10.10**. O Rust 1.90.0 já
validado na VM atende o fitter existente, mas não essa reconstrução do librsvg.
Isso NÃO torna a versão de AOM incompatível com Linux e não justifica alterar
o fitter, o renderer ou baixar a versão de librsvg.

O preflight somente lista toolchains já instaladas. Se existir uma compatível,
poderá ser usada explicitamente apenas para esta build. Se não existir,
pararemos para autorização de uma toolchain adicional isolada; não instalar,
substituir ou mudar o default Rust automaticamente.

Há também pontos de reprodutibilidade a fechar **antes** de construir o bundle:
a receita upstream usa nightly não fixado, cargo update --workspace e um patch
por URL de pull request. Precisam ser congelados/registrados todos os inputs
de build e o Cargo.lock resultante, além dos números das bibliotecas. O arquivo
deploy/ubuntu-parity-sources.lock.json fixa apenas os fontes já inspecionados
e a meta 3.14.1; está explicitamente marcado como plano, não lock de um binário
validado. Nenhum suposto sucesso de instalação foi registrado.

Não executar posix.sh original: pressupõe /root, /deps, /target, /packaging e
limpezas de container. Não instalar Docker/WSL, não adicionar libvips global
e não executar npm ci no runtime que já funciona nesta rodada.

## 3. Roteiro manual seguro — EXECUTAR SOMENTE ESTE PRIMEIRO ESTÁGIO

Copiar para a pasta pessoal do Ubuntu os dois arquivos suplementares:

- ChromaPath-ubuntu-parity-plan.zip
- ChromaPath-ubuntu-parity-plan.zip.sha256

Não substituir ChromaPath-ubuntu-validation.zip nem seus arquivos extraídos.
No terminal Ubuntu, executar cada bloco separadamente, esperando terminar.

Primeiro entrar na pasta onde foram copiados:

```bash
cd "$HOME"
```

Conferir o suplemento:

```bash
sha256sum -c ChromaPath-ubuntu-parity-plan.zip.sha256
```

Esperado: ChromaPath-ubuntu-parity-plan.zip: OK. Se não aparecer OK, parar.

Extrair para OUTRA pasta, sem sobrescrever:

```bash
unzip -n ChromaPath-ubuntu-parity-plan.zip -d "$HOME/chromapath-parity-plan"
```

Executar a checagem com o Python que já existe, sem ativar ou criar outro venv:

```bash
bash "$HOME/chromapath-parity-plan/run-preflight.sh"
```

Este comando verifica hashes dos dois snapshots, lê Sharp e lista ferramentas,
toolchains, RAM e disco. Não instala, não compila, não converte imagem, não
inicia worker e não roda os testes concluídos. Sua única escrita é um JSON
NOVO em validation-results. Se o JSON já existir, não sobrescrever: enviar o
arquivo existente. Recursos são inventariados sem inventar um mínimo de RAM
ou disco para uma build que ainda não foi medida. Plano: um processo de build
por vez; a concorrência do worker não é alterada.

**PARAR AQUI e devolver parity-preflight-20261014.json.** Dependendo da lista
real, confirmaremos se há necessidade de autorização adicional. Não há um
comando seguro de build completo já aprovado para executar com Rust 1.90.

## 4. Próximos estágios condicionais — não executar ainda

1. Fechar os inputs de build e, somente se necessário/autorizado, dispor de
   compilador adicional isolado que satisfaça o librsvg. Manter Rust 1.90/fitter.
2. Adaptar e revisar a receita fixada em diretório de trabalho novo, com todos
   os paths contidos nele, nenhum sudo/make install global, um job de build,
   sem limpeza de pastas anteriores. Compile failures param; não trocar versões.
3. Produzir bundle libvips 8.18.6/AOM 3.14.1 e manter Sharp 0.35.4/Node 24.14.1.
   Não editar versions.json para simular versão. Registrar inputs, flags,
   toolchains, log e hashes reais do binário. Igualdade de versões NÃO prova
   igualdade de pixels. Este novo runtime continua privado/experimental.
4. Em runtime separado, copiar o WASM/fitter já validados, sem recompilá-los,
   e criar recibo linux-build.json com os hashes reais, approved_for_production=false.
   Verificar snapshot, binários e cada versão antes de tocar no oracle.
5. Executar apenas o frozen-simple primeiro; parar na PRIMEIRA diferença real.
   Só se for exato seguir para frozen-medium e depois frozen-heavy, sem reabrir
   o gate científico 54+12 ou os testes Linux já concluídos.

O suplemento já inclui parity_compare.py e hashes Windows de referências
salvas. Ele observa os bytes RGB do pipe e as matrizes integradas sem mudar
o renderer, a integração, os candidatos, as fases, a métrica ou as decisões.
Valida input, candidatos/wrappers antes do render e compara cada render/
matriz imediatamente. Também compara controles, todos os scores/rankings,
abstenções e SVG selecionado. Nunca injeta pixels/decisões Windows no Linux.
As referências são exportadas de arrays/PNGs já existentes, sem fits/renders
novos no Windows. Diferença real encerra a execução e gera relatório privado;
nenhuma correção ou tolerância automática.

Exemplo de comando FUTURO, somente depois de validar o runtime separado e seu
linux-build.json. A pasta linux-parity-aligned ainda não foi criada/compilada:

```bash
"$HOME/chromapath-vm/ChromaPath-validation/.venv-linux/bin/python" -B "$HOME/chromapath-parity-plan/tools/ubuntu_vm/parity_compare.py" frozen-simple --project "$HOME/chromapath-vm/ChromaPath-validation" --runtime "$HOME/chromapath-vm/ChromaPath-validation/runtime/linux-parity-aligned"
```

Não usar esse comando para burlar o renderer antigo: ele recusa qualquer
diferença de versão antes de gerar fits/renders/scores.

## 5. CRLF/LF — prova independente e proposta NÃO APLICADA

Bytes recebidos no TAR 711dd52fce364662... foram comparados diretamente:

| Observação do legado simples | Windows | Linux |
| --- | --- | --- |
| Bytes | 357 | 352 |
| CRLF | 5 | 0 |
| SHA-256 original | f49b40729b3470773706489a5099e13b0b740dfca9d4f4524b750c8544db4a2c | b5a52e18af5eb7d1738791d31ded0b336c3ca2850990beb26a88aa623471a48c |

Após SOMENTE CRLF → LF em memória, os bytes e SHA-256 são idênticos.
A árvore XML, os atributos, os paths, coordenadas, transforms e fills são
idênticos. Os bytes originais Windows e Linux foram renderizados pelo MESMO
renderer Windows congelado em 1x/4x/8x: todos os buffers RGB e tamanhos foram
idênticos. Isto prova irrelevância de EOL nesse caso, **não** paridade entre
os dois engines de plataformas diferentes, ainda bloqueada pela AOM.

Origem da diferença: src/vectorize.py:39 e :56 usam Path.write_text(...,
encoding='utf-8') sem newline explícito. O TextIOWrapper padrão escreve LF
como os.linesep: CRLF no Windows e LF no Linux. VTracer usa writeln! para
gerar o texto; a simplificação cromática substitui fills e não reserializa
as quebras. A diferença observada é de escrita Python, não da geometria.
Ver [documentação Python 3.12](https://docs.python.org/3.12/library/io.html#io.TextIOWrapper).

Menor proposta: passar newline='\n' nas DUAS gravações de SVG público em
src/vectorize.py. Não aplicada; aguardar autorização explícita. As gravações
experimentais de SVG em ferramentas também precisariam política consistente
se fosse decidido regenerar suas referências. Não editar arquivos históricos.

Os 36 SVGs históricos foram somente lidos e seus hashes atuais conferidos.
Todos possuem CRLF: sua regeneração com LF alteraria **36/36 hashes**, sem
alteração geométrica por isso. A auditoria registrou hashes hipotéticos em
memória, sem mudar a baseline ou abrandar sua comparação estrita.

Relatório: outputs/backend-investigation/ubuntu-vm/newline-parity-20261014.json.
Somente 7 testes NOVOS das ferramentas de preparação; suites antigas não
repetidas. Nenhuma edição de src/, API, candidata, renderer ou SVG de produção.

## 6. Decisão pendente de evidência manual

Ainda NÃO é A: o oracle Linux não foi comparado após alinhar a biblioteca.
Ainda NÃO é B: não temos divergência real depois do alinhamento.
Não há evidência para C: AOM 3.14.1 possui suporte Linux; falta executar a
build apropriada com inputs controlados e pré-requisitos autorizados.

Estado honesto: **paridade pendente de preflight manual/build isolada**.
Sem deploy, commit, push, nova regra ou mudança de serialização.

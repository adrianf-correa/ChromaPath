# Próximas etapas do ChromaPath

Este é o ponto de retomada atualizado em 14 de outubro de 2026.

## Checkpoint atual: bundle nativo compilado, runtime NÃO ativado

Retomada e610beb7cb8d4f0c8ba0f41ccd714f0c concluiu com exit 0 em
1035,7 s (~17,3 min), um job. Log/relatório recebidos byte-exact e auditados.
resume-build-report.json SHA f9e1a2454f10e2c9ad35d9e411b9655c0bf91874444cf9d787383eb37da7a79d.
libvips ELF final produzido; mapa de link registra AOM. Probe real retornou
200193 v3.14.1. AOM static archive preservado da primeira build e seu hash
comparado com o manifesto anterior. Todas as 28 versões nativas do relatório
são iguais à proveniência frozen Windows (Sharp ainda não carregado aqui).

Bundle no Ubuntu: /home/adrian/chromapath-native-alignment-20261014/packaging/sharp-libvips-linux-x64.tar.gz.
SHA a4100424a28b48a7c890526b1e08284b53ad1499664e5bd38a31983dc25b68e5.
libvips-cpp SHA 09bf66bd3dba83f6152dba72d9649600e8a6cd7edf16cf3c9757479af63fd7bf.
282 arquivos protegidos/runtime anterior conferidos e intactos. Candidata,
serialização, qualidade, contratos HTTP e concorrência inalterados.

NÃO repetir build/preparo. Próximo depende de autorização: montar runtime
experimental separado, carregar com o MESMO Node/Sharp/addon/WASM/fitter e
conferir biblioteca real/todas as versões antes de comparar frozen-simple.
Na primeira diferença real de resultado, parar/reportar; não mudar renderer
nem abstenções/métricas. Runtime original e SVGs históricos permanecem intactos.
Ainda NÃO atribuir A/B/C: metadados/compilação não provam equivalência oracle.
Não é artefato de deploy Render; sem deploy/commit/push.

## Histórico anterior

## Checkpoint atual: retomada desde Fontconfig autorizada

Usuário autorizou explicitamente retomar a compilação, sem ativação/oracle.
native_resume.py valida hashes do recibo e3955141dfeb4c1ab4bf0b9827296123,
draft c13c90a70b6d10e45ebb1d5d7c002b5a0d9a7e325fa685c2ce9f08385b43df97,
target anterior, fontes e snapshot antes de criar marcador atômico one-shot.
Preserva original native-build.log/report e usa NOVOS resume-build.log/report
dentro da recuperação. Mantém Rust 1.92, um job e opções originais; somente
Meson privado 1.11.0 é colocado primeiro no PATH desse processo.

guest_build.ps1 -ResumeFromFontconfig transfere só o novo launcher para
arquivo ausente na pasta privada e compara tamanho/SHA256 antes de executar.
Acompanhamento lê o novo log; relatórios chegam ao Windows com hashes conferidos.
Não repete preparo, dependências concluídas, testes científicos ou toolchains.
A segunda passagem FreeType com Harfbuzz continua obrigatória na receita original.

4 testes NOVOS do launcher passaram (one-shot, autorização e prova AOM).
Sintaxe/argumentos conferidos localmente. Aguardando senha local/execução real;
não declarar build concluída ou paridade. Falha exige parar, preservar e reportar.
Prova final exige ELF, AOM compilada 3.14.1, mapa de link e versões nativas
frozen iguais, sem substituir o runtime nem executar oracle automaticamente.

## Histórico anterior

## Checkpoint atual: build parou no requisito Meson; recuperação privada preparada

**Recuperação concluída no Ubuntu e auditada no Windows:** recibo
guest-meson-recovery-20261014-e3955141dfeb4c1ab4bf0b9827296123 confirma
Meson privado 1.11.0/Python 3.12.14, Meson do sistema 1.10.1 antes/depois,
255 arquivos wheel conferidos por RECORD e 712 fontes Fontconfig intactas
exceto seus dois patches upstream esperados. Target preservado: 671 arquivos
e 6 symlinks; snapshot 282 intacto. Três relatórios recebidos byte-exact e
hashes do manifesto/draft conferidos. Compilação NÃO retomada.

Meson privado: /home/adrian/chromapath-meson-recovery-20261014-e3955141dfeb4c1ab4bf0b9827296123/venv/bin/meson.
Draft novo hash c13c90a70b6d10e45ebb1d5d7c002b5a0d9a7e325fa685c2ce9f08385b43df97.
Próximo: autorizar retomada controlada desde Fontconfig, com launcher
separado que valida esses hashes e gera NOVOS log/relatório. Não executar
recipe-draft.sh antigo, não apagar scratch, não ativar runtime ou rodar oracle.

### Preparação dessa recuperação (histórico)

Build c79798c3d1c44c1a925c9942fe481db3 rodou 1274,7 s, depois parou
no Fontconfig 2.18.3: exige Meson >=1.11.0, mas APT instalado é 1.10.1.
Log/relatório recebidos byte-exact. Pico RSS de filho 724396 KiB; disco
ao parar 7761887232 bytes livres. Não atribuir o erro a RAM/disco.
Runtime/candidata/serialização/oracle inalterados. O preflight anterior
não verificou corretamente o requisito de Meson das fontes congeladas.

Usuário autorizou preparar Meson privado e verificar retomada, preservando
o que compilou. Novo lock separado deploy/ubuntu-meson-recovery.lock.json
fixa wheel oficial Meson 1.11.0 por SHA256; Python >=3.7, py3-none-any,
nenhuma transitive obrigatória sem extras. Fontes Meson congeladas foram
examinadas: maior mínimo é 1.11.0 do Fontconfig. Não mudar lock APT histórico.

guest_meson_recovery.ps1 transfere só wheel/lock/helper para pasta NOVA
0700. native_meson_recovery.py cria venv privado sem pip/bootstrap/network,
descompacta o wheel validado pelo RECORD e gera entrypoint privado.
Confere Meson /usr/bin antes/depois, verifica fontes Fontconfig com SOMENTE
os dois patches upstream, hashes de todo target já compilado e snapshot.
Gera draft bloqueado de retomada no Fontconfig usando nova _build-meson-1.11.0.
Não repete primeiros componentes; mantém segunda passagem FreeType com
Harfbuzz, já exigida pela receita original. Sufixo após Harfbuzz é idêntico.

6 testes NOVOS de segurança da recuperação passaram; nenhum teste científico
antigo repetido. Controlador/sintaxe/argumentos conferidos localmente.
Próximo: senha local e revisar recovery-report.json recebido antes de retomar
compilação. Nenhuma recuperação Linux comprovada até chegar esse recibo.

## Histórico anterior

## Checkpoint atual: preparo concluído; compilação isolada autorizada

Recibo guest-preparation-20261014-7c63e23efc8644f2843760efd16e5d1e
confirma preparo real bem-sucedido, snapshot 282 intacto e quatro relatórios
recebidos byte-exact. Cargo 350 → 346 por poda das features upstream, sem
adição/atualização de pacote. Manifesto e lock conferidos no Windows.

Usuário autorizou explicitamente compilar com Rust 1.92 existente omitindo
somente -Zlocation-detail=none / -Zfmt-debug=none, um job em scratch privado.
tools/ubuntu_vm/guest_build.ps1 pede senha local, recusa sobrescrever build
existente, invoca o launcher já transferido e acompanha o log por leituras.
Recebe relatório/log com tamanho/SHA conferidos. Não repete preparo nem
instala toolchains. Ativação do runtime e execução do oracle NÃO autorizadas.
A execução precisa de nova senha local; não declarar compilação concluída.
Primeiro controlador de build f469afb9d93c46d294bbc584d5a1c72b parou antes
de qualquer chamada Guest Control: ProgressAction conflitou com parâmetro
reservado do PowerShell. Corrigido para TaskProgressCallback, com teste real
local usando somente credencial pública fictícia. Não foi falha Linux/build.

## Histórico de transferência

## Checkpoint atual: arquivos vazios confirmados; cópia corrigida aguarda execução

A tentativa aa72e749c4fe4ab7a9a1244528e65e0a retornou sucesso na cópia
por arquivo, mas sha256sum recusou o documento de checksum. Diagnóstico
somente de leitura em guest-transfer-inspect-20261014-85fa5b71b6b54dbf886afa156391c2a2/
inspection-report.json comprovou AMBOS os arquivos com 0 bytes e SHA256
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855.
No Windows continuam 200483716 bytes (ZIP) e 95 bytes (checksum), com
hashes íntegros. Preparo/extração/build não começaram. Não é diferença
algorítmica ou prova de corrupção do pacote de origem.

O controlador deixou de usar NoReplace no transporte: a implementação
oficial de GuestSessionTask::fileCopyToGuest cria o arquivo e depois o
considera existente nesse modo, pulando a escrita. A evidência da VM é
compatível com esse defeito; a instalação binária não foi instrumentada.
Proteção de destino agora é explícita: nova pasta exclusiva 0700, UID 1000,
nome completo permitido e ausência de arquivo/symlink conferida antes de
cada cópia. Primeiro checksum pequeno; tamanho e SHA256 obrigatoriamente
comparados por arquivo, depois sha256sum -c antes de extrair/preparar.
Relatórios recebidos também têm destino novo e tamanho/SHA verificados.
Tentativas anteriores preservadas; nada apagado, nenhum gate afrouxado.

Somente transferência e preparo offline pendentes estão autorizados.
Aguardar novo recibo real antes de considerar o preparo concluído.

## Histórico anterior

## Transferência interrompida antes do preparo — controlador corrigido

Recibo guest-preparation-20261014-8872ebd4700b438ca30603a005ce6066 confirma
probe UID 1000/home adrian/snapshot 282 e criação privada com sucesso.
A cópia do ZIP falhou com VBOX_E_IPRT_ERROR: destino diretório já existente,
ao combinar --target-directory com --no-replace. Nenhum prepare.sh/build
foi executado. Não é incompatibilidade de Python/Rust/renderer nem falha
de senha. Diagnóstico foi lido do log local sem credenciais.

guest_prepare.ps1 foi corrigido para copiar um arquivo por chamada, com
destino COMPLETO /pasta/nome.zip ou /pasta/nome.zip.sha256 e --no-replace
preservado. Tentativa anterior não foi apagada nem sobrescrita; próximo
controlador usa outra pasta privada. Repetir SOMENTE transferência/preparo
pendentes com nova autenticação local, não Ubuntu/toolchains/tests concluídos.
A execução desta correção ainda aguarda a senha local; não declarar sucesso.

## Checkpoint mais recente: acesso direto VirtualBox comprovado; preparo aguarda senha local

Teste de Guest Control executado de fato na VM Ubuntu Facul, UUID
c12f6baf-5c17-4498-99eb-b48344edf250: /usr/bin/id retornou sucesso como
adrian, UID 1000. Usuário confirmou ACESSO CONFIRMADO e recibo Windows
guest-access-20261014/access-fb891b9e779c405881582a60745aa72c.json confirma.
Isso prova somente acesso, NÃO biblioteca alinhada, build ou paridade.

tools/ubuntu_vm/guest_prepare.ps1 automatiza a próxima etapa autorizada:
senha local oculta via stdin do VBoxManage, probe read-only do snapshot,
transferência do ZIP fixado para pasta NOVA 0700 fora do projeto, checksum
Linux, extração isolada, prepare.sh e recepção dos relatórios. Sem arquivo
de senha, argumentos/env com credencial, instalação, remoção ou build.
Se scratch existente for encontrado, preservar e parar, sem repetir preparo.

Controlador atual aberto no Windows aguarda nova senha local; estado em
guest-preparation-20261014-8872ebd4700b438ca30603a005ce6066/controller-report.json.
Cópia/preparo ainda NÃO executados neste checkpoint. Próximo: usuário entra
senha local; revisar prepare-report.json/Cargo.lock recebidos antes de build.
Fontes oficiais/ZIP/snapshot e restrições científicas continuam preservados.

## Checkpoint ATUAL: cargo-c funciona; preparação nativa offline seguinte

Captura Ubuntu confirma `cargo-c 0.10.10+cargo-0.86.0`; checksum oficial do
archive também foi confirmado pelo usuário. APT terminou e dpkg mostrou ii
para os nove helpers principais, incluindo autotools-dev. Rust 1.92 existe
separado; 1.90 permanece active/default. Não repetir instalações ou suites.
Os estados pendentes descritos nas seções abaixo são HISTÓRICOS.

Novo kit fonte em ubuntu-vm/native-alignment-20261014/ChromaPath-native-inputs.zip.
38 inputs oficiais/receita/patches e 350 crates com hashes originais congelados.
Roteiro curto: docs/ubuntu-native-alignment.md. Executar SOMENTE prepare.sh
no Ubuntu; fonte/vendorização/lock offline e scratch separados. Enviar
chromapath-native-alignment-20261014/prepare-report.json; não executar draft.

Compilação preparada mas condicional à revisão desse resultado e dos flags
de diagnóstico nightly omitidos para reutilizar Rust 1.92 estável. Nenhuma
build ou ativação foi executada, nenhum AOM atual substituído. Sem A/B/C
de paridade ainda, sem Render/commit/push, sem EOL/candidata alterados.

## Comando corrigido; usuário reporta progresso normal — aguardar conclusão

Primeira tentativa digitada manualmente falhou na resolução: cmake recebeu
4.22.3 no lugar de 4.2.3 e pkgconf/libpkgconf7/pkgconf-bin perderam o g.
Havia também erro NOSSO de transcrição: a simulação original mostrava
autotools-dev=20240727.1build1, não 20240727.1. Correção registrada no lock,
helper e roteiro. Não considerar a validação anterior dos pins como prova
contra esse erro: ela verificava consistência entre arquivos, não a imagem.

Usuário corrigiu o comando e reportou "seguiu normal". Isso indica progresso,
não confirmação final de instalação. Não repetir apt/Rust/suites. Esperar
terminar e voltar ao prompt; próximo passo é conferir as ferramentas instaladas
pela saída final/consulta read-only, depois preparar cargo-c isolado.
Nenhuma instalação executada pelo agente, nenhum renderer/produção alterado.

## Rust adicional confirmado; apt simulado sem upgrades — instalação helpers pendente

Capturas posteriores ao preflight: Rust 1.92.0 instalado e 1.90 permanece
active/default. Não repetir instalação/verificação Rust. Duas capturas apt
confirmam 0 atualizados, 15 novos, 0 removidos, 202 não atualizados. Registrar
não atualizados como informação, não como falha ou tarefa de distro upgrade.
As 15 versões exatas, incluindo sete transitivas, foram registradas no lock
experimental deploy/ubuntu-build-tools.lock.json. Nenhum pacote desses foi
instalado pela sessão Windows; instalação real Ubuntu aguarda comando manual.

Próximo: executar apt-get --no-upgrade --no-remove com as 15 versões fixadas
do roteiro docs/ubuntu-build-tools.md, sem -y; usuário deve confirmar S somente
se plano ainda mostrar 0 atualizados/15 novos/0 removidos. Se mudar ou alguma
versão faltar, parar e enviar saída; não soltar pins/atualizar distro.
Depois confirmar instalação e preparar cargo-c no prefixo isolado. Não iniciar
build completa, scores, novo gate, mudança de renderer/newline ou produção.

## Preflight recebido; ferramentas adicionais autorizadas (14/10)

JSON enviado pelo usuário confirma snapshot 282 intacto, só AOM divergente,
apenas Rust 1.90 e nove helpers ausentes. MemAvailable 1.799.568 KiB/disco
10.048.413.696 bytes: não representam mínimo de build medido.
Após pedido explícito, usuário respondeu "Vambora": autoriza Rust adicional
isolado e ferramentas faltantes, não troca de default/toolchain/pipeline.

Novo plano em deploy/ubuntu-build-tools.lock.json e roteiro curto em
docs/ubuntu-build-tools.md. Rust 1.92.0 GNU Linux x64 oficial confirmado com
componentes/hashes; instalar side-by-side com perfil minimal/--no-self-update.
Primeira ação manual pendente: instalar SOMENTE essa toolchain e devolver saída.
Não exigir repetir preflight/suites ou transferir novo pacote para esse passo.

Depois conferir versão/default e simular apt dos oito helpers, sem upgrades
ou remoções de pacotes existentes; registrar versões nativas antes de instalar.
cargo-c 0.10.10 tem asset oficial Linux x64 musl verificado em memória: quatro
ELF64 sem PT_INTERP, hashes fixados. Preferir prefixo novo por usuário, sem
cargo install global/compilação extra/libssl-dev. Execução Linux ainda pendente.
Receita do renderer completo continua por preparar/fixar transitivas, sem
alteração de AOM/runtime existente. Não declarar bloqueio resolvido ou A/B/C.
Sem deploy/commit/push, nova serialização ou ciência/qualidade alteradas.

## Dois bloqueios de paridade — roteiro preparado, preflight manual pendente (14/10)

Não repetir Ubuntu/toolchains/suites já concluídas. Não aumentar RAM por
obrigação presumida. O usuário autorizou somente alinhar a dependência e
diagnosticar EOL; NÃO autorizou mudança de serialização.

Confirmado: libaom 3.14.1 (Windows) contra 3.15.0 estática no bundle Linux
@img/sharp-libvips-linux-x64@1.3.3, embora Sharp 0.35.4 seja igual. Fonte AOM
3.14.1 oficial para Linux inspecionada e SHA registrado no novo lock de plano.
Não existe substituição fiel por apt ou pelos dois bundles antigos examinados.

NOVO requisito factual: librsvg 2.62.91 congelado exige Rust >=1.92.0 no
Cargo.toml; Meson exige cargo-cbuild >=0.10.10. Rust 1.90 já validado continua
intacto e serve ao fitter, não à reconstrução completa do renderer. Não
reinstalar/atualizar esse Rust nem mudar o renderer para contornar o requisito.
Listar primeiro toolchains existentes; se faltar compatível, pedir autorização
para uma adicional isolada. Fechar também inputs transitivos do build antes
de executá-lo: receita upstream possui nightly flutuante/cargo update/patch PR.

Próximo passo MANUAL: suplemento separado
`outputs/backend-investigation/ubuntu-vm/parity-plan-20261014-final/ChromaPath-ubuntu-parity-plan.zip`
e checksum, sem reexportar ZIP original. Seguir `docs/ubuntu-parity-blockers.md`:
copiar, conferir checksum, extrair fora do snapshot e executar SOMENTE
parity_plan.py com .venv-linux existente. Devolver JSON e parar antes de instalar.
Este suplemento ainda NÃO contém um bundle alinhado/compilado. Não enviar ao
usuário um comando de build que sabidamente falha com Rust 1.90.

Observador futuro parity_compare.py preparado: igualdade de versões obrigatória
antes dos fits, compara input/candidatos/wrappers, bytes RGB do pipe, pixels
integrados, controles, scores/rankings/abstenções e SVG selecionado. Para na
primeira diferença real. Reutiliza 54/54/108 observações Windows salvas para
simple/medium/heavy; nenhum fit/render Windows novo, nenhum gate 54+12 refeito.

EOL fechado no caso simples: 357 bytes/5 CRLF Windows, 352 bytes/0 CRLF Linux;
normalização APENAS de EOL em memória dá bytes/XML/atributos/geometria idênticos.
Buffers RGB iguais em 1x/4x/8x no MESMO renderer Windows frozen. Não confundir
isso com paridade entre plataformas, ainda não executada. Origem: write_text
sem newline explícito em src/vectorize.py:39/:56. Proposta mínima newline='\\n'
NÃO aplicada. 36/36 hashes históricos mudariam se SVGs fossem regenerados LF;
os 36 atuais foram somente lidos, conferidos e preservados.

7 testes NOVOS passaram. Fonte/candidata/renderer/API/concorrência intactos.
Não atribuir A/B/C ainda: A exige oracle alinhado executado, B exige divergência
posterior ao alinhamento, C exige impossibilidade Linux ainda não demonstrada.
Estado: paridade pendente de preflight/build autorizada. Sem commit/push/deploy.

## Evidência recebida da VM — build Linux concluída, gate AOM bloqueado

O usuário executou os passos na VM e enviou capturas:
Ubuntu 26.04 x86_64, Python do sistema 3.14.4 preservado; Python 3.12.14
instalado isoladamente por uv 0.12.23; checksum/282 arquivos do snapshot
verificados; Node 24.14.1 e Rust 1.90.0 disponíveis. O fitter nativo compilou
com warnings, sem erro de compilação. Não executar cargo fix.

A sonda Linux reportou linux_executed=true, UID 1000 e somente uma diferença
no dicionário de versões do renderer: **AOM Windows 3.14.1 / Linux 3.15.0**.
renderer_exact=false e oracle_parity_executed=false: a checagem estrita
funcionou; isso NÃO é regressão medida de SVG nem aprovação Linux.
A evidência foi recebida por imagem, não por execução remota desta sessão.

O lock mantém Sharp 0.35.4 em ambas as plataformas, mas seleciona
@img/sharp-win32-x64 no Windows e @img/sharp-linux-x64 +
@img/sharp-libvips-linux-x64 1.3.3 no Linux. Não é justificativa para alterar
provenance.json, apagar a key AOM ou trocar versões indiscriminadamente.

O usuário executou legado simples: o teste estrito retornou
svg_byte_exact=false/passed=false. Diagnóstico read-only: referência Windows
tem 357 bytes/5 CRLF; somente convertendo essas quebras para LF em memória,
ela tem 352 bytes/SHA-256
`b5a52e18af5eb7d1738791d31ded0b336c3ca2850990beb26a88aa623471a48c`.
Esse é exatamente o hash do SVG Linux enviado pelo usuário. Portanto,
nesse caso todo o conteúdo além das quebras de linha é idêntico; não há
mudança geométrica/cromática no arquivo. O teste byte-exact segue reprovado,
sem normalização de artefatos, relaxamento do gate ou aprovação geral Linux.

Capturas adicionais da VM: suíte Python selecionada executou 71 testes,
com **69 aprovados e 2 skips**, sem falhas; fitter **1/1 aprovado**;
visioncortex **131/131 aprovados + 2/2 doctests**, zero falhas/ignored Rust.
Esses são resultados manuais da suíte exportada, não os 305 testes completos
do workspace Windows. Skips não demonstram contenção de descendentes POSIX.

Prova HTTP legado recebida da VM por duas capturas: real_loopback_http=true,
POST 202; queued → processing → completed; segundo job manteve queued;
API PID 50734 e worker PID 50743; processos separados; SVG HTTP idêntico
em bytes ao pipeline direto **Linux**, SHA-256
`b5a52e18af5eb7d1738791d31ded0b336c3ca2850990beb26a88aa623471a48c`;
input SHA correspondente à referência; relatório de remoção de temporários,
sem execução de provedor e sem mudança de candidata/protocolo.
windows_svg_byte_exact=false/production_approved=false permanecem: o hash
é o mesmo LF já diagnosticado; não houve nova divergência do conteúdo desse
SVG simples. Não declarar aprovação Windows/Linux byte-exact nem oracle.

TAR recebido e auditado diretamente: SHA-256
`711dd52fce36466229b8f6974b504150c86e6a10bf06e735b1b8311012aacab0`,
cópia preservada e `received-audit.json` em
`outputs/backend-investigation/ubuntu-vm/`. Os bytes recebidos confirmam,
por comparação direta em memória, apenas os cinco EOL no legado; os JSONs
confirmam HTTP e gate AOM. Candidate/WASM hashes declarados pelo manifesto
correspondem à proveniência Windows; binários nativos e logs completos de
testes não vieram no TAR (contagens de testes continuam baseadas nas capturas).

Investigação read-only do pacote oficial Linux fixado 1.3.3: integridade npm
verificada; AOM está ligado estaticamente no libvips-cpp.so.8.18.6, não como
libaom dinâmica substituível pelo apt. O arquivo ELF possui a versão 3.15.0,
e a receita do gitHead `6e5971d333377743163edc3ad9e5d0b897abcbc9` confirma
VERSION_AOM=3.15.0/BUILD_SHARED_LIBS=FALSE. Todos os demais números dessa receita
coincidem com os frozen. Não usar main, cujas dependências já mudaram.
Pacotes Linux 1.3.2 e 1.3.1 foram somente inspecionados: trazem AOM antiga,
mas alteram também outras bibliotecas (vips, rsvg, fontes etc.); rejeitados
como substituição fiel, sem instalação/downgrade.

Próxima hipótese operacional: preparar build Linux isolada baseada na receita
identificada, com AOM 3.14.1 e demais versões preservadas. Não executar script
upstream cru: assume /deps,/root,/target,/packaging e contém limpezas para
container, incompatíveis com a VM normal sem adaptação/guards de caminhos.
Antes do build, obter espaço livre atual da VM; o inventário de 12 GiB é
anterior às instalações. Não repetir testes concluídos nem mexer no snapshot
original, na candidata, no gate de versões ou em SVG. Resolver EOL à parte.
O oracle permanece bloqueado até resolver a identidade do renderer por
empacotamento e repetir a checagem, sem relaxamento nem mudança da candidata.
Nenhum novo score oracle, ajuste, gate científico, commit/push ou deploy.

## Continuação — Ubuntu existente no VirtualBox (06/10)

O usuário confirmou uma VM Ubuntu já existente e escolheu esse ambiente.
**Não instalar WSL2/Docker.** A ausência de ferramenta detectada no PATH na
rodada anterior não prova inexistência da VM. Seu runtime ainda não foi
acessado/executado por esta sessão.

Preparado snapshot transferível em
`outputs/backend-investigation/ubuntu-vm/ChromaPath-ubuntu-validation.zip`,
com checksum, fontes/locks Rust exatos, WASM aprovado e referências Windows.
Clonar o Git sozinho seria incompleto porque há alterações não commitadas
e assets ignorados. Não fazer commit/push para transportar o estado.

Guia: [ubuntu-vm-validation.md](ubuntu-vm-validation.md).
Primeiro passo manual: executar inventário dentro do Ubuntu e enviar a saída.
Os comandos de instalação assumem Ubuntu 24.04 x86_64/Python 3.12; não trocar
versões ou adicionar repositórios para forçar o guia se o inventário divergir.

Sondas `tools/ubuntu_vm/` reutilizam conversor/supervisor originais, com
injeção explícita de runtime ELF experimental; não ativadas em produção.
Manifesto de Linux permanece approved_for_production=false. A checagem
completa das versões Sharp/libvips continua estrita e pode bloquear o oracle;
nesse caso enviar runtime-check.json, sem relaxar hashes/bibliotecas.
Depois: suíte selecionada Python/Rust, legado e HTTP, três core referências
oracle + HTTP simples. Paridade Linux continua **não executada** até a VM
retornar evidências. Candidata, src, HTTP, qualidade e concorrência intactos.

## Checkpoint mais recente — Linux / piloto Render Flex (06/10)

**Decisão C — pacote runtime Windows incompatível com Linux, paridade ainda
não executada.** O protótipo privado local permanece aprovado. Este computador
não possui Docker/VM nem WSL instalado; não foram instalados recursos de
virtualização, criado serviço Render ou iniciado deploy pago.

Concluído nesta rodada:

- Receita Linux de validação legado com base oficial por digest, Python/wheels
  fixados por hashes e usuário não-root; resolução de dependências verificada,
  **não** instalação Linux. Harness recusa reportar Windows como Linux e
  retorna pendência do oracle mesmo se o legado Linux passar.
- Referências existentes simple/medium/heavy do oracle exportadas sem repetir
  fits/scores/gate; referência pequena legado nova. Core e HTTP completo são
  etapas diferentes e não podem ser confundidas na comparação.
- SDK Render 1.2.0 real verificado offline, sem registrar/rodar tarefa:
  obrigatório Retry.wait_duration_ms corrigido com retries=0; idempotência
  por tentativa e consulta de status. Nome da dependência uvicorn corrigido.
- Modelo experimental de dispatcher persistente/testes de três jobs,
  simultaneidade, erro, timeout, restart, duplicação e dispatch ambíguo.
  Nenhuma vaga é liberada por timeout lógico enquanto executor ainda ativo.
- 301 Python passaram, zero skips/falhas; Rust anterior 131+2+1 reutilizado
  porque as fontes não mudaram; candidata, contrato HTTP, fila, API legada,
  corpus e os 36 SVGs preservados por verificações de hash.
- Plano de armazenamento compartilhado, segurança, frontend/polling e
  checklist/custo documentados em [private-pilot-deploy.md](private-pilot-deploy.md).

### Próximas ações, em ordem

1. Disponibilizar Linux real (host existente ou autorizar instalação
   Docker/WSL2, possivelmente com privilégio/restart). Executar a receita
   legado e conferir relatório, permissões, processos, timeout e cleanup.
2. Homologar runtime Linux do oracle sem alterar lógica: Node/Sharp,
   fitter Rust nativo e proveniência por plataforma. Node/fitter PE e hashes
   Windows não podem ser aceitos como Linux; não contornar a verificação.
   Exige escopo/autorização posterior para eventual ajuste só de packaging.
3. Comparar os cinco casos representativos nas mesmas etapas, inclusive
   decisões e SVG byte/exact; testar encerramento POSIX/queda abrupta.
4. Implementar stores remotos temporários e factory de composição. Sugestão
   mínima: Postgres privado (estado/ledger/blobs) e TTL independente.
   Variáveis e interfaces documentadas não tornam esses conectores prontos.
5. Ligar dispatcher a SDK/store reais, validar reconciliação sem redespachar
   job pesado, global ativo=1, mensagens duplicadas e restart cloud.
6. Solicitar autorização explícita de gasto; somente então executar a
   checklist do piloto privado Flex e medir RAM/tempo/custo reais.

Não retomar geometria, otimizar algoritmo ou alterar candidata nesta etapa.
Não publicar o oracle nem iniciar o 54+12 novamente. Sem commit/push.

## Checkpoint mais recente — jobs Web assíncronos PRIVADOS (05/10)

Decisão operacional adotada: **fila e um job pesado por vez**.
Protótipo experimental implementado em `api/jobs_app.py`, separado da API
legada. Fluxo real validado: upload → HTTP 202/job_id → queued → worker
separado/processing → completed → SVG. Segundo job permaneceu queued.
Perfis legado e frozen-oracle privado reproduziram seus SVGs byte a byte.

**Validação final:** 288 Python passaram, zero skips/falhas (32 novos);
131 Rust + 2 doctests + 1 fitter reutilizados, fontes inalteradas.
Hashes da candidata/API legada/corpus/36 SVGs conferidos. Nenhuma regeneração
ou gate científico desnecessário nesta rodada.

`api/app.py`/`POST /vectorize` continuam intactos; o oracle não foi exposto
publicamente. Nenhuma candidata/qualidade/perturbação/supersampling mudou.
Sem nova otimização/benchmark/gate científico e sem commit/push.

### O que já está implementado

- Contratos `POST /jobs`, `GET /jobs/{id}` e `GET /jobs/{id}/result`
  numa app separada que exige token privado e raiz dedicada.
- SQLite FIFO com claim transacional, token de tentativa, um processing
  global; supervisor local exclusivo, processo descartável por conversão.
- Publicação integral/atômica, sem SVG parcial; erro público genérico,
  timeout 600 s, sem retry automático. Nenhuma porcentagem fictícia.
- Inputs e outputs temporários: fila/input 1 h; resultado/metadata 1 h após
  término; input removido no término, scratch limpo e sweep de expirados.
  16 MiB por upload/16 pendentes são limites operacionais configuráveis,
  não regras de qualidade. Exclusão física offline espera retomada.
  Início do processamento renova o prazo; tentativa abandonada expira seus
  arquivos sem liberar a vaga antes de confirmar encerramento.
- Worker privado oracle opt-in reutiliza faixas exatas já aprovadas;
  CLI/produção não trocam silenciosamente seu transporte.
- Interfaces JobStore/ArtifactStore/Executor e adaptador Render isolado.
  Task Flex/600 s/retry zero definido com função de execução injetada.
  Adaptador validado com cliente simulado, **não** com execução cloud real.
- Contrato de frontend documentado, sem redesign/implementação de nova UI.

Inicialização, HTTP, estados, política de limpeza e limites:
[oracle-architecture.md](oracle-architecture.md), seção “Web assíncrona”.
Prova reproduzível `tools/async_job_audit.py` e evidências:
`outputs/backend-investigation/async-jobs/`.

### Próximos gates operacionais — sem retomar geometria

1. **Linux/runtime:** empacotar Node/Sharp/WASM/fitter numericamente equivalentes.
   A build atual Windows não comprova execução em Render; validar também
   timeout/queda do supervisor e término de todos os descendentes.
2. **Cloud store:** implementar/adotar JobStore compartilhado e ArtifactStore
   temporário remoto. SQLite/disco local não são compartilhados entre
   instâncias on-demand; não lançar o adaptador como se já fossem.
3. **Dispatcher serial:** persistir run_id, reconciliar falhas/dispatch ambíguo
   e manter no máximo uma execução pesada. A capacidade de paralelismo do
   Render não é controle de concorrência 1. Confirmar término antes de liberar.
4. **Pilot privado Render Flex:** até 1 CPU/4 GB segundo documentação atual;
   medir a implantação real, sem assumir 512 MiB seguros ou SLA local de 123 s.
   SDK/conta/run reais ainda não usados. Não publicar oracle nesse pilot.
5. **Só depois**, conectar o contrato assíncrono ao frontend existente,
   com auth/ownership apropriados, armazenamento/cleanup independente,
   observabilidade e política de operação. Não antecipar redesign/beta público.

No Windows, timeout/sucesso usam Job Object testado. POSIX usa process group
no timeout normal, mas recusa recuperação automática de tentativa anterior
sem confirmação de encerramento; abrupta/SIGKILL ainda exige validação real.
O orçamento de ~2 GiB por execução continua ponto inicial conservador a validar,
acrescentando OS/API. Não otimizar novamente o algoritmo para contornar deploy.

## Checkpoint anterior — orçamento Web encerrado, decisão B (05/10)

**Rodada concluída. B — viável com fila/recursos controlados; ainda caro.**
Não retomar o piloto, benchmarks, 24 perfis limitados, concorrência/stress
ou validação 20+66: todos têm resultados preservados em
`outputs/backend-investigation/oracle-web-budget/`, consolidados em
`decision.json`.

O modo experimental `band-pipe`, 128 linhas nativas e cache Sharp desligado,
reproduz exatamente a candidata. No mesmo conjunto de cinco, full → faixas:
média **20,338 → 27,944 s**; pior/Cubo **89,523 → 123,477 s**;
pico simultâneo RSS **925,80 → 459,05 MiB (−50,42%)**.
Mais avaliações por extração (351 → 1.809), sem mais candidatos/observações.
Não há garantia de eliminar o framebuffer interno do renderer.

**Correção de comunicação fechada:** erro após cabeçalho termina o worker,
gera EOF explícito e não escolhe SVG parcial. Incidente antigo/intervenção
manual preservados; caso real sob 512 MiB agora falha em ~1,050 s, sem
watchdog. Nova conversão saudável thin-neck: 54 renders, decisão/SVG exatos.

**Validação:** 86 inputs, 80 aplicáveis/seis N/A, 5.373 renders frescos já
verificados. Reutilizados após certificado de alteração somente no ramo
fatal; não rerenderizados nesta retomada. **256 Python**, zero skips;
**131 Rust + 2 doctests + 1 fitter** reutilizados, fontes inalteradas.
**36 SVGs legados regenerados/exatos**, hashes/corpora/API conferidos.

512 MiB de commit falhou nas seis entradas; 1/2/4 GiB concluíram seis/seis.
Não traduzir Windows Job/commit em tamanho garantido de VM Linux.
Fila com 1/2/3 workers e dois Cubos simultâneos testados. Dois Cubos levam
~199 s por imagem; concorrência aumenta contenção. Um worker + coordenador
chegou a ~1.280 MiB de commit.

### Próximo passo permitido — decidir implantação, sem mudar qualidade

1. Escolher o compromisso operacional: full mais rápido/mais RAM, ou faixas
   exatas mais lentas/menos RAM. **Faixas ainda não são o transporte padrão**.
2. Escolher plataforma e orçamento para validar: ponto inicial de planejamento
   2 GiB de execução, um worker em fila e dois núcleos distintos; 4 GiB para
   discutir dois workers. Acrescentar OS/API e medir limites/quota reais;
   não apresentar esses números como servidor mínimo comprovado ou SLA.
3. Se Linux for escolhido, empacotar e validar o fitter/renderer equivalente
   antes de ativar. Portabilidade não foi demonstrada nesta rodada Windows.
4. Somente com autorização, implementar fila assíncrona/limite de workers
   e conectar o perfil à Web. API e padrão permanecem legados; nenhum novo
   cap/timeout público foi criado.
5. Não reabrir geometria, candidatos, MSE, supersampling, perturbações ou
   estabilidade para reduzir custo. Não fazer commit/push sem autorização.

Detalhes e limitações: [experiments.md](experiments.md), seção “Orçamento Web”,
e [oracle-architecture.md](oracle-architecture.md).

## Checkpoint anterior — performance exata, decisão B (05/10)

**B — ganho grande, mas ainda caro. Qualidade congelada.** O oracle continua
opt-in (`--frozen-oracle`), padrão legado e API sem ativação.

O profile antes de otimizar encontrou dois dominantes: rasterização
125,722 s e integração 127,016 s nos cinco casos, de um total de 323,818 s.
351 observações usavam 356 Nodes e 3.456 avaliações por faixa. Implementação
agora compartilha um renderer por imagem, envia um lote sequencial,
materializa um raw por observação e integra por pipe/faixas com halo.
Soma horizontal vetorial float64 comprovadamente exata; nenhum filtro,
footprint, candidato, grade, score, seleção, abstensão ou early-exit mudou.
Cache exato funciona em duplicatas, mas hits canônicos são zero; não está
ativado para reter raw desnecessário.

**Validação fresca:** 20/20 desenvolvimento e 54+12 completos; 80 aplicáveis,
seis não aplicáveis, 5.373 renders novos. RGB bruto, integrações por valores
e bits, scores/rankings/pares/abstenções/SVGs exatos. Cinco trade-offs aceitos
preservados. 249 Python, 131 Rust + 2 doctests + 1 fitter; 36 SVGs legados
regenerados/exatos. Corpora e lógica científica preservados.

**Benchmark, mesma amostra:** média oracle **66,559 → 21,489 s (3,097×)**,
mediana **18,763 → 2,742 s**, pior/Cubo **248,575 → 94,160 s**.
Legado atual média 0,210 s. Nodes 356 → 10; renders permanecem 351.
**RAM aumenta:** pico simultâneo observado ~484,67 → 924,04 MiB.
Python/Node máximos separados depois 193,18/851,64 MiB; não somar os picos.
Não considerar essa versão pronta para web síncrona rápida/servidor 1 GiB.

### Próximo passo permitido

Decidir orçamento e execução no servidor (latência, RAM, concorrência/fila),
sem ativar oracle na API por iniciativa própria. Há espaço para discutir
outras otimizações exatas ou, somente mediante nova autorização, estudo
semântico separado. Não baixar supersampling/perturbações, remover variantes,
aproximar MSE ou alterar política de estabilidade para acelerar.

Resultados/limites: [experiments.md](experiments.md), seção “Performance exata”;
[arquitetura](oracle-architecture.md). Evidências:
`outputs/backend-investigation/oracle-exact-performance/`.
Sem commit/push. Falhas antigas de geometria não foram investigadas.

## Checkpoint anterior — integração controlada validada (05/10)

O usuário classificou os cinco trade-offs reais como **A — aceitáveis** e
autorizou integrar a candidata congelada. A implementação está em
`src/oracle/`, com ativação explícita por `use_oracle=True` ou
`main.py --frozen-oracle`. O padrão e a API web permanecem no perfil legado.
Nenhuma regra/threshold/candidato/score/perturbação foi alterado.

**Validação:** 20/20 desenvolvimento e 60/60 aplicáveis do gate exatos;
seis thin-lines continuam não aplicáveis. Novos backend/seleção/fits;
scores recalculados sobre pixels históricos com SVG/grade/hash verificados,
mais 324 renders novos de controles completos, benchmarks reais completos
e duas conversões CLI de ponta a ponta. Erro numérico observado zero.
Somente um comando elegível muda perante a base aprovada.
**245 Python, 131 Rust + 2 doctests e 1 teste do fitter** aprovados.
**36/36 SVGs legados regenerados e exatos**. Os 12 finais do novo perfil
diferem do stock pela base já aprovada; o oracle muda cinco deles versus
`normal`, exatamente os cinco trade-offs aceitos.

**Custo alto:** na amostra de cinco imagens, média 0,225 → 66,559 s;
pior 0,609 → 248,575 s; razão das médias 295,56×. Pico Python
227,36 → 478,50 MiB, Node 301,94 MiB separado. Valores descritivos de
uma execução por perfil/entrada, não SLA/global nem pico agregado.
Nenhuma otimização ou mudança da lógica nesta rodada.

### Próxima decisão

1. Revisar o custo documentado antes de ampliar a ativação: não apresentar
   esse perfil como apropriado a uma requisição web síncrona rápida.
2. Com autorização específica, planejar empacotamento/execução no servidor
   e eventual investigação de performance preservando equivalência. Não
   começar novas heurísticas nem retomar geometria nesta etapa.
3. Manter o legado disponível e o perfil aprovado explicitamente controlado.
   A implantação Linux ainda exige build/validação equivalente do fitter;
   não foi demonstrada por este checkpoint Windows local.
4. Aguardar autorização antes de commit/push. Nenhum realizado.

Detalhes quantitativos e limites: [experiments.md](experiments.md), seção
“Integração controlada autorizada”; [arquitetura](oracle-architecture.md).
Evidências em `outputs/backend-investigation/oracle-production-integration/`.
Os manifests históricos continuam intactos, inclusive sua antiga ausência
de autorização; este checkpoint registra a autorização humana posterior.

## Checkpoint anterior — gate equivalente completo, decisão B (05/10)

**B — PASSA COM RESSALVAS. Não integrar ainda.** A infraestrutura está
concluída; o C operacional anterior permanece como histórico, não rejeição
da candidata/MSE. A candidata original continua congelada e experimental.

66/66 inputs processados/classificados: 60 aplicáveis com as 27 condições
completas e seis thin-lines **not-applicable / no eligible segment**.
Não são falhas, abstenções ou sucessos artificiais. Execução limpa desde
o começo: 1.620 realizações, 154 candidatos distintos, 4.158 renders novos.

O bloqueio vinha do guard de 100 milhões de pixels em sharp::OpenInput,
antes de produzir pixels/integrar. As grades chegam a 100.763.268 pixels.
Nova infraestrutura versionada: mesmo engine/full canvas/densidade/fill,
saída RGB por faixas e integração exata; somente o guard de cabeçalho
desligado. Renderer anterior intacto. Sem resize, troca de filtro, uso de
4× no lugar de 8×, nova MSE ou mudança da decisão pareada/fallback.

Prova antes dos bloqueados: **540 comparações exatas** em simples,
thin-neck, seam, arcs, triple-junction e Mickey, nos fatores/fases/origens
congelados; zero erro de pixels, integração, MSE, ranking ou decisão.
Todos os **54 resultados anteriormente avaliáveis** também se reproduziram
exatamente na execução limpa, incluindo auditorias independentes completas.
Não afirmar memória global estritamente limitada: caches, hash raw e
máscaras independentes ainda podem ocupar buffers integrais; a integração
não requer framebuffer float64 de alta resolução. Pico Node observado
309,765625 MiB, não garantia formal.

Controlados: 48 avaliados; **37 normal, 11 outra, 14 abstenções distintas,
oito aliases exatos**. 47/48 regret zero nas duas escalas; triple-junction
192 fase0.5 mantém regret 1,3125/0,28125 px² por melhoria perdida no fallback.
Mesmos sinais anteriores: zero pioras de máximo de borda/cobertura perdida,
três de média/p95, seis de intrusão, um de perímetro grid e três de
componentes raster. Sem nova desconexão vetorial demonstrada; evidência
anterior continua válida pelas geometrias/renders exatamente preservados.
arcs-192-phase0 e curved-stroke-384-phase0 NÃO foram considerados resolvidos.

Reais: **12/12 avaliadas, sete normal / cinco start, duas abstenções**.
12/12 regret cromático zero em 4× e 10/12 em 8×. small-regions-noisy e
robot-noisy mantêm normal, com resíduo 0/0,03125 px² cada. Não zerar por
tolerância. Mickey conserva o regret secundário >8 de 4/4 pixels, sem
alteração da saída escolhida; área cromática principal 0/0.

**Cinco trade-offs, nenhuma melhoria incondicional proclamada:**

- Quatro detached/unique-detail clean/noisy reproduzem exatamente o efeito
  ciano/azul anterior. Área -0,75/-0,234375 px², mas excesso ciano
  +0,875/+0,921875 e borda média +0,019037/+0,036770 px. Mesmo trecho
  lateral; quatro casos correlacionados. Não houve nova investigação causal.
- Cubo: área -2,1875/-2,015625 px² e falta vermelha -10,6875/-10,640625,
  mas excesso +8,5/+8,625. Curva local muda ~0,311 px; máximo/p95 de borda,
  contatos, componentes e furos iguais. Apenas magnitude/região/medidas
  foram registradas, não uma nova regra ou correção.

Todos os 12 continuam in-scope e no corpus, sem exclusão por resultado.
Medidas reais são proxies raster, não GT vetorial. A limitação congelada
de referência RGB sem alpha versus branco continua em Cubo/Mickey;
falta de canvas vetorial totalmente opaco no Cubo é preexistente.

**Próximo passo exige decisão explícita de engenharia:** revisar se os
trade-offs de composição ciano/azul e cobertura/excesso vermelho são
aceitáveis para o uso do produto, acompanhados dos regrets e limitações.
Não há mais bloqueio de infraestrutura a investigar. Não descongelar,
ajustar, criar veto/threshold/exceção ou integrar automaticamente. Somente
após autorização definir eventual rodada causal ou integração versionada;
esta execução não autoriza nenhuma delas.

Relatório atual: outputs/backend-investigation/frozen-oracle-equivalent-gate/
**gate-report.md**, **gate-decision.json**, gate-summary/results/review.json,
infrastructure-diagnosis.json, equivalence-proof.json, preregistration.json,
logs de testes e final-preservation.json. O relatório anterior permanece
intacto em frozen-oracle-final-gate/. Não chamar o gate aberto de virgem.

Candidata SHA256 e4b58f644f84ecf29d480bf1a4ee6e974ef3c6d7047104c7dd84604170c502f5;
novo registro pré-score 86c85a3e94b1ce92ce1a8e940a258d9c22029ace5db070f7b09311bc30713fa7.
**222 Python, 131 Rust e dois doctests passaram, sem skips/falhas.**
119 arquivos críticos, 36/36 SVGs, 3.479 arquivos reservados, development
original/scope-v2 e 9.096 arquivos do gate anterior preservados. Sem
mudança em src/, produção, Rust ou candidata; sem commit/push.

## Checkpoint anterior — gate 54+12 aberto; sem aprovação de integração (02/10)

**C — falha de execução/aprovação do gate completo**, não rejeição científica
da MSE RGB. A generalização no corpus completo continua inconclusiva.
Não integrar, ajustar ou descongelar automaticamente a candidata.

Os 66 inputs foram tentados com a candidata intacta; 54 concluíram as
27 condições. Dos 54 controlados, 48 avaliados: **37 normal, 11 outra
variante, 14 abstenções entre variantes distintas, oito aliases exatos**.
47/48 com regret zero em 4× e 8×; triple-junction-192-phase0.5 tem
1,3125/0,28125 px² por fallback. start e both vencem normal sempre, mas
alternam entre si. Esta é uma melhora perdida, não piora nova da saída.
As seis thin-lines não têm subtrecho elegível; não recebem score fictício.

Das 12 reais, seis foram avaliadas: Logo/Mickey mantêm normal; os quatro
detached/unique-detail clean/noisy escolhem start. Regret cromático zero
nas seis não significa ausência de trade-off. Nos quatro robôs, área total
melhora 0,75/0,234375 px², mas excesso/borda da classe ciano pioram.
Uma curva ciano sob a borda azul muda até ~0,317 px; ~1,61 px² da faixa
alterada permanece exposta. Parte dos novos rótulos é antialias/classificação,
parte é ciano vetorial real onde a referência nativa é azul-escura. Registrar
trade-off localizado, sem afirmar desconexão ou materialidade comprovada.

Cubo, vaca, small-regions-clean/noisy e robot-clean/noisy não completam 8×:
o renderer congelado limita a 100 milhões de pixels e as grades chegam a
100,76 milhões. Erro confirmado: **Input image exceeds pixel limit**.
Não reduzir entradas, trocar limite/renderer ou aceitar só 2×/4× nesta rodada.
Todas as 12 reais são in-scope pela inspeção anterior aos scores; nenhuma
foi excluída/substituída. Ausentes permanecem inconclusivas, não aprovadas.

Sinais controlados: zero pioras de erro máximo/perda de cobertura; três
pioras numéricas de média/p95, seis aumentos de intrusão, um de perímetro
grid e três mudanças de componentes raster. A auditoria das triple-junctions
mostra conexões azuis contínuas nos fragmentos examinados; não confundir
componentes 4-conectados com topologia vetorial. Três casos têm troca local
de cobertura versus intrusão com ganho total; não criar tolerância global.
As falhas preexistentes de arcs/curved-stroke não foram consideradas resolvidas.

**Próxima decisão necessária, antes de qualquer integração:** como viabilizar
a instrumentação em tamanho nativo e relatar os casos sem trecho elegível,
e como tratar a ressalva de composição ciano/azul. Também permanece a
limitação congelada de RGB sem alpha versus renderer em branco. Qualquer
revisão autorizada deve ser versionada e preservar o histórico; o gate já
foi aberto e não pode voltar a ser chamado de virgem. Não desenvolver
correção/threshold/novo candidato com base nesses resultados automaticamente.

Artefatos em outputs/backend-investigation/frozen-oracle-final-gate/:
preregistration.json (registro anterior aos scores), subarcs-frozen.json,
gate-results/review/summary.json, **gate-report.md**, **gate-decision.json**,
renderer-limit-proof.json, real-proxy-witnesses.json e diagnósticos locais.
Candidata SHA256 e4b58f644f84ecf29d480bf1a4ee6e974ef3c6d7047104c7dd84604170c502f5;
119 arquivos críticos intactos; 36/36 SVGs e 3.479 arquivos reservados exatos;
development original/scope-v2 preservados. 216 testes Python sem skips,
131 Rust e dois doctests passaram. Nenhuma alteração em src/, Rust de
produção, protocolo ou candidata; sem commit/push. O indicador histórico
gate_executed=false no arquivo congelado foi preservado; execução/decisão
novas são registradas separadamente, sem reescrever o congelamento.

## Checkpoint anterior — scope-v2 avaliado; decisão A com ressalvas, candidata congelada para o gate (02/10)

Avaliada **a mesma candidata**, sem ajuste, nos 20 inputs principais:
16 controlados reutilizados e quatro gráficos novos. Os três borderline
ficam separados; a fotografia não foi avaliada. Corpus original e scope-v2
permanecem congelados e byte-exact. A avaliação está em
`outputs/backend-investigation/development-out-of-sample-scope-v2-evaluation/`.

Protocolo mantido: normal/start/end/both; aliases exatos contados uma vez;
mesma MSE RGB, integração exata, fatores 2/4/8, oito fases por fator mais
controle de origem — **27 realizações por input**. Escolha somente por
dominância estrita em todas as comparações pareadas; senão normal. Sem
threshold de margem, pesos, vetos ou exceções. Os quatro subtrechos novos
foram registrados antes dos fits/scores; não houve retry por resultado.

Resultado: **12 preferências estáveis, cinco controles com aliases exatos,
três indistinções com fallback**; 45 candidatos distintos no estrato principal.
Regret de área zero nos 20 em 4× e em **18/20 em 8×**, não 20/20 nas duas
resoluções. Ganhos mantidos em changing-ribbon-256 e unequal-waist-128/256,
sem piora de borda/cobertura e com contatos/componentes/furos preservados.

| Gráfico novo | Preferência / escolha final | Regret de área 4× / 8× |
| --- | --- | ---: |
| Papagaio OpenMoji | normal estável | 0 / 0 |
| Bússola OpenMoji | indistinta entre fatores; fallback normal | 0 / 0,3125 px² |
| Gato Twemoji | quatro variantes exatamente equivalentes; normal | 0 / 0 |
| Veleiro Twemoji | normal estável | 0 / 0,09375 px² |

As duas ressalvas foram examinadas, não zeradas por tolerância. Bússola:
end piora a área em 0,125 px² em 4× e melhora 0,3125 em 8×; RGB também
troca preferência entre 2/4× e 8×. A geometria alternativa muda de verdade
(até 0,955 px), mas quase toda a faixa alterada fica encoberta. Veleiro:
start piora a área em 0,625 px² em 4× e melhora só 0,09375 em 8×; normal
vence RGB nas 27 condições e é melhor na área/borda média da cor da vela
nas duas resoluções. Diferença geométrica máxima da alternativa: 0,050 px.
Não há alternativa consistentemente melhor no conjunto de medidas.

Decisão **A apenas para avançar ao gate**, por julgamento explícito desta
evidência finita: os resíduos são de classificação/amostragem de bordas
misturadas, sem regressão nova de saída — os quatro gráficos escolhem
normal. Não são controles idênticos, ruído de máquina ou prova de igualdade
entre métricas. A métrica secundária >8 também tem regrets 0/3 pixels na
bússola e 2/2 no veleiro, registrados. Não existe nova regra numérica para
aceitar resíduos futuros. Estas ressalvas devem acompanhar o próximo gate.

Borderline, reutilizados sem novos scores: MSI MAG conservador estável e
MSI PRO conservador por fallback, ambos sem regret; arte abstrata mantém
a discordância importante de métricas 1,0625/0,703125 px². Sua causa completa
segue não fechada; não é prova de desconexão vetorial. Nenhum deles contou
para aprovação, nem levou a ajuste da candidata.

**Congelamento formal:** candidate-frozen.json registra protocolo/candidatos,
abstenção, seleção prévia de subtrecho, corpus/resultados, 119 hashes de
fontes/binários, WASM/fitter, Node e versões de rasterização. Não mudar mais
métrica, candidatos, fallback ou rasterização antes do gate. Não integrar
produção. Esta rodada avaliou uma intervenção local pré-registrada por
imagem, não a otimização conjunta de todos os subtrechos.

**Próximo passo:** executar a candidata congelada no gate reservado 54+12
em outra rodada autorizada; ainda não foi executado. Comparar todas as
medidas e as ressalvas acima. Não considerar arcs/curved-stroke resolvidos.
212 testes Python passaram, sem skips, incluindo integrações Rust/WASM;
36/36 SVGs e todos os 3.479 arquivos protegidos permanecem idênticos.
Nenhuma mudança em src/, Rust, produção ou implementação anterior da
candidata. Sem commit/push. Artefatos: evaluation-summary.json, tables.md,
regret-diagnostic.json, decision.json e candidate-frozen.json.

## Checkpoint anterior — escopo oficial revisado; corpus scope-v2 congelado, sem avaliação (02/10)

O README é a definição oficial do produto: logos, ícones, mascotes e
ilustrações raster. Fotografias não são o foco do MVP; gradientes, brilhos
e efeitos metálicos são limitações, não uma proibição automática de toda
ilustração que os contenha.

A revisão de inclusão usou somente o README e as imagens de entrada, não
scores ou vencedores. Os dois wallpapers MSI são **borderline**, porque
contêm marcas mas predominam textura/renderização metálica. A arte abstrata
local-photo-a também é **borderline**, pois sua forma é essencialmente um
gradiente luminoso. A paisagem local-photo-c é **out-of-scope**: fotografia.
Nenhuma das quatro entradas anteriores é claramente in-scope.

O corpus original e seus resultados permanecem integralmente preservados.
A revisão versionada está em
`outputs/backend-investigation/development-out-of-sample-scope-v2/`:

- estrato principal: os mesmos **16 controlados + quatro gráficos externos
  in-scope** (OpenMoji papagaio/bússola; Twemoji gato/veleiro);
- estrato separado de limitações: os três borderline originais;
- fotografia excluída somente da lista ativa, sem apagar qualquer arquivo.

Os quatro gráficos foram escolhidos antes de qualquer fit/score novo,
baixados como PNGs já publicados de duas coleções independentes e
inspecionados visualmente. Revisões Git imutáveis, atribuição/licenças,
hashes originais/preparados e política de entrada estão registrados.
São quatro desenhos, mas apenas dois estilos externos; não representam
sozinhos diversidade completa de logos/artistas. Fontes 618×618 reduzidas
para 256×256 e 72×72 mantidas sem ampliação. Canvas inteiro, sem recorte,
redesenho ou fase; transparência composta em branco antes do prepared,
conforme protocolo opaco RGB de entrada, sem modificar métrica/candidata.

**Estado:** referências/entradas congeladas e verificadas; nenhum fit,
subtrecho novo ou score calculado para scope-v2. Os resultados anteriores
não são resultados da revisão e a candidata não está aprovada por esta
reclassificação. A arte abstrata e suas ressalvas continuam documentadas
como limitações, não foram apagadas por terem discordância.

**Próximo passo, ao retomar a avaliação:** usar explicitamente o manifesto
scope-v2, preservar/reutilizar as 16 entradas controladas e registrar os
subtrechos das quatro novas entradas antes dos fits/scores. Executar a
candidata/protocolo já definidos sem qualquer ajuste e reportar o estrato
principal separado dos borderline. Não rodar a ferramenta antiga com seu
diretório fixo como se ela consumisse automaticamente a revisão. Não
consumir o gate 54+12 nem promover produção nesta etapa.

209 testes Python passaram, sem skips (201 anteriores + oito testes de
instrumentação/revisão nesta execução). 36/36 SVGs e todos os 3.479 arquivos
protegidos continuam idênticos. README, src/, Rust, candidata, métricas e
produção intactos; sem commit/push. A investigação causal da arte abstrata
foi pausada quando o usuário priorizou esta revisão de escopo.

## Checkpoint anterior — corpus independente congelado; oracle recebe B out-of-sample (02/10)

A autorização posterior resolveu a condição de parada: criado
**development-out-of-sample**, separado do gate, com **16 controlados
novos + quatro imagens locais independentes**. O 54+12 foi preservado
integralmente e não recebeu nenhum score do novo oracle.

Referências originais em plano 240×180, escalas nativas 128×96 e 256×192,
sem reaproveitar corpos, contornos ou fases do gate. Oito cenas: drifting-leaf,
swept-hook, changing-ribbon, unequal-waist, oblique-interface,
branching-valley, nested-window e occluded-comb. Há curvas/arcos, inflexões,
estreitamentos, contatos, interfaces oblíquas, detalhes, furos e oclusão.
As imagens locais são três artes do sistema e uma fotografia, não quatro
fotografias; origem/hashes registrados, sem licença de redistribuição assumida.

### Congelamento e avaliação sem ajuste da candidata

Referências, prepared/inputs RGBA, topologia conhecida e não duplicação
validados antes dos fits/scores. Revisada somente uma expectativa topológica
errada de occluded-comb após inspecionar a referência; desenho/parâmetros
intactos e registro inicial mantido. As sobreposições e o antialias tornam
seus componentes raster dependentes da escala; não inventar topologia exata.

Um subtrecho por entrada, escolhido por comprimento geométrico entre os
intervalos elegíveis **antes dos fits/scores**. Quatro intervenções existentes,
sem retry por resultado. Todos os 20 casos foram avaliáveis: 48 candidatos
distintos, 27 realizações por caso, mesma MSE/integração/fatores/fases/origens.
O teste é de intervenções locais compostas, não otimização conjunta do SVG.

Resultado: 13 preferências estáveis, quatro controles com aliases exatos e
três casos de indistinção com geometrias distintas. Fallback normal mantido.
120 verificações de origem/direção no contorno fechado físico e 96 renders
de reversão em duas condições foram iguais; não houve reseleção de splice.

### Decisão B — ainda não congelar a candidata para o gate

- **16/16 controlados compatíveis**, regret de área zero em 4× e 8×.
  Ganhos em 8×: changing-ribbon-256 −14,625 px²; unequal-waist-128
  −4,921875; unequal-waist-256 −0,421875. Borda melhora/não piora,
  cobertura, contato e topologia preservados em relação a normal.
- **3/4 imagens locais compatíveis** na área de classes cromáticas proxy;
  uma ressalva principal: local-photo-a, apesar do nome, é uma arte abstrata.
  start ganha MSE em todas as condições, margem normal−start
  +0,140552…+0,411650, mas piora a área proxy em **1,0625/0,703125 px²**
  (4×/8×). Não possui verdade vetorial ideal; não chamar isso de prova
  de desconexão vetorial.
- local-photo-c (a fotografia) mantém normal, melhor pela área de classes,
  mas tem regret de **2 pixels nativos em 8×** no diagnóstico secundário
  de erro máximo de canal >8 já existente. Não esconder a divergência
  entre métricas nem introduzir tolerância para anulá-la.

No contraexemplo principal, start expande o preenchimento visível
4,9375/4,46875 px², sem retração de handles, perda de cobertura ou mudança
de ordem. A classificação cromática fica mais fragmentada; uma máscara
direta do fill aumenta componentes em 4× mas diminui em 8×. Essa evidência
delimita um trade-off RGB contínuo × fronteiras/classes em composição suave,
não certifica uma nova ilha vetorial. Nenhuma regra foi corrigida para salvá-lo.

**Menor próximo passo, sujeito à decisão do usuário:** investigar somente
essa discordância entre RGB e área/fronteiras na composição suave, sem
ajustar candidata, score, threshold ou fallback. Há só um contraexemplo
principal: ainda não demonstramos um mecanismo comum a uma família inteira.
Não partir ao gate 54+12 antes de resolver a ressalva ou decidir aceitá-la.

Evidências: outputs/backend-investigation/development-out-of-sample/
preregistration.json, preregistration-validated.json, corpus-frozen.json,
subarcs-frozen.json, oracle-report.json, independent-review.json,
decision.json, tables.md; diagnóstico visible-fill-diagnostic.json no caso.
201 testes Python passaram (196 anteriores + cinco novos), sem skips;
36/36 SVGs de produção e todos os 3.479 arquivos do corpus protegido
permanecem idênticos. Código anterior, Rust e produção intactos.
Sem commit ou push. Detalhes/reprodução em experiments.md.

## Checkpoint anterior — expansão out-of-sample suspensa antes dos scores (02/10)

A inspeção solicitada encontrou somente o corpus maior **54+12** já usado
nas investigações. Aplicada a **Parte I** do pedido: não consumir esse
conjunto automaticamente como expansão de desenvolvimento. Não houve
novos fits, candidatos, renders, scores ou gate nesta rodada.

### Inventário e ausência de conjunto independente

- `junction-tip-geometry`: 24 entradas; `junction-tip-counterexamples`:
  18; `junction-tip-stress`: 12. Total: 54 controladas, nove cenas em
  96/192/384 px e fases 0/0,5.
- `junction-tip-regressions`: as mesmas 12 imagens locais, incluindo os
  seis arquivos de samples/fixtures/. Nenhuma imagem adicional em samples/.
- Os 130 subtrechos de `splice-gap-geometry/report.json` pertencem a
  **60 dessas 66 entradas**, não a um corpus novo. Outro trecho/contorno
  do mesmo raster não constitui uma entrada independente do gate.
- Nos 161 relatórios de primeiro nível com identidades `case` em
  backend-investigation, os únicos nomes aparentemente externos são
  `thin-lines`, `rectangle-corner` e `seam`: aliases de entradas do gate.
  Input/prepared das fontes e SVG control foram comparados por bytes.
- Os 12 relatórios históricos em outputs/geometry/ também reutilizam
  entradas do mesmo conjunto, sem identidade externa.

**Lista de expansão registrada: nenhuma**, deliberadamente. Não escolher
uma amostra protegida nem apresentar uma seleção baseada nos resultados
como pré-registro. A inspeção utilizou identidades, fontes e igualdade de
artefatos, não scores para escolher casos.

### Decisão necessária antes de retomar

1. **Preservar o 54+12** e preparar/fornecer um corpus de desenvolvimento
   independente, registrando entradas e subtrechos antes da avaliação; ou
2. Autorizar explicitamente usar um subconjunto do 54+12 no desenvolvimento,
   reconhecendo a reutilização e definindo depois uma validação independente.

Recomendação: primeira opção. Não gerar um novo corpus silenciosamente para
contornar a condição de parada, nem chamar os 130 subtrechos de holdout.
O 54+12 já tem exposição histórica a outras investigações: preservá-lo nesta
rodada não o torna uma validação estatística intocada.

Após a decisão, cumprir o restante do pedido sem mudar o protocolo:
pré-registro; quatro variantes existentes e deduplicação; 27 condições
pareadas; sinais/rankings; fallback retrospectivo; área 4/8×, borda,
cobertura, contato/topologia e regret; representações equivalentes; decisão
A/B/C sustentada pelos casos novos. **Essas etapas não foram executadas.**

Nesta rodada não há decisão A/B/C de generalização. Mantém-se apenas a
**A limitada aos seis contrastes anteriores**, sem promoção para produção.

Verificação atual: **196 testes Python passaram, sem skips, em 23,666 s**;
**36/36 SVGs de produção iguais por SHA256** à baseline nas três coleções
salvas, sem regeneração. Código, Rust, parâmetros e artefatos experimentais
preservados; somente experiments.md e este checkpoint foram atualizados.
Sem commit ou push. Inventário detalhado em experiments.md.

## Checkpoint anterior — A experimental para estabilidade pareada; intervalos absolutos rejeitados (02/10)

Concluído o estudo de indistinção com os mesmos 17 candidatos.
**27 condições por caso**: fatores 2/4/8 × oito fases subpixel,
mais três controles de origem inteira. Geometria, prepared, MSE,
fills/ordem e pesos fixos. Mudou somente a janela da grade de alta
resolução; reintegração por áreas exatas para o mesmo pixel nativo,
incluindo células parciais nas bordas. Sem filtros adicionais.

**Descoberta central:** os intervalos dos scores absolutos se
sobrepõem em todos os casos distintos, até thin-neck. Esses
intervalos não identificam a abstensão esperada. Os scores variam
quase juntos; a comparação pareada sob a mesma realização separa
deriva comum de mudança real de preferência.

| Caso | Preferência pareada | Gap mínimo→máximo, RGB² |
| --- | --- | --- |
| thin-neck | final em todas as condições | +4,266409→+4,868790 |
| arcs384 | final em todas as condições | +0,089098→+0,120938 |
| seam | normal em todas as condições | +0,198922→+0,247580 |
| triple | inicial em todas as condições | +0,035592→+0,044549 |
| arcs192 | indistinção: normal/final alternam | −0,000351→+0,002522 |
| curved | todas as variantes são a mesma geometria | empate exato por realização |

Cada gap é score do rival menos score do candidato na **mesma**
grade, não novo score, voto ou média usada para escolher. Nos
quatro casos úteis, o vencedor supera todos os rivais em todas as
realizações. Arcs192 troca em 2× nas fases (0,5;0,5) e (0,75;0,75);
o controle inteiro da primeira repete a troca, não é evento independente.
Nenhum threshold de margem ou tolerância de empate foi criado.

### Fallback conceitual, somente retrospectivo

- Pela sobreposição dos intervalos absolutos: retorna normal em
  todos os casos e descarta melhorias. Regret de área 8×: 8,421875
  em thin-neck, 3,1875 em arcs384, 0,421875 na triple. Rejeitado.
- Pela estabilidade pareada: final em thin-neck/arcs384, normal
  em seam/arcs192/curved, inicial na triple. Regret de área 8× zero
  nos seis; em 4× arcs192 tem 0,0625 px², demais zero. Não foi
  implementada política de seleção no pipeline.

**Decisão A desta linha, limitada à leitura pareada na amostra atual.**
Os dados justificam estudar expansão experimental com fallback para
normal diante de ausência de preferência robusta. Não aprovam a
leitura dos intervalos absolutos, uma política universal, confiança
estatística ou promoção do protocolo à produção.

### Controles e limites preservados

45/51 renders padded alinhados são byte-identical aos anteriores;
as seis exceções mudam seis subpixels, com mapa igual em todos os
candidatos do caso/fator. 47/51 controles da origem inteira têm
imagem integrada igual; exceções arcs384 8× têm deriva comum de
MSE +0,000295294, sem mudança relevante das margens pareadas.
Não esconder essas diferenças por arredondamento.

Cobertura, borda, contato e topologia dos quatro vencedores robustos
foram reanalisados nas referências independentes 4/8×. Os trade-offs
preexistentes de intrusão em thin-neck/arcs384 e silhueta/contato na
triple continuam documentados; a abstensão não os elimina. A ligação
vetorial da triple permanece provada no SVG intacto; sua franja não
foi considerada resolvida. Nenhum novo fit/candidato geométrico.

**196 testes Python passaram sem skips; 36/36 SVGs de produção
idênticos por hash**, sem regeneração. 459 renders de amostragem
experimentais; fonte SVG, src/, Rust, fitter e produção intactos.
Sem gate 54+12, 130 subtrechos, commit ou push. Dirty state preservado.

### Menor próxima rodada

Medir a generalização das margens pareadas e do fallback conceitual
num conjunto experimental maior, antes de definir política operacional.
Não derivar cutoff dos valores da tabela nem alegar garantia em
fases não testadas. Restauração global de tangentes e álgebra P5/P1
continuam encerradas; variante direta do oracle continua rejeitada.

Evidências: outputs/backend-investigation/splice-raster-sampling/
protocol.json, controls-report.json, report.json e tables.md.
Cada candidato tem min/max/média/desvio/amplitude, scores e rankings
por realização, margens pareadas, covariação e fallback independente.
Novos: tools/splice_raster_sampling_audit.py e
tests/test_splice_raster_sampling_audit.py. Detalhes em experiments.md.

## Checkpoint anterior — protocolo integrado parcialmente robusto: B (02/10)

Concluída a hipótese autorizada de avaliar os mesmos 17 candidatos
na grade nativa: render salvo 1/2/4/8×, média exata de blocos em
float64 e mesma MSE contra prepared. 68 renders, SVGs e referências
preparadas tiveram hashes conferidos; **zero novos fits, candidatos
ou renders**. Resultados anteriores reutilizados integralmente.

**Decisão B: parcialmente robusto.** Os vencedores em 2/4/8×→1× são
iguais nos seis contrastes. Rankings completos iguais em cinco;
arcs192 troca a ordem de variantes praticamente equivalentes.
1× não foi exigido como condição de concordância nesta hipótese.

| Caso | Escolha nos três fatores | Margens 2/4/8×→1×, RGB² |
| --- | --- | --- |
| arcs-384 .5 | final | 0,119056 / 0,120938 / 0,110956 |
| thin-neck-192 .5 | final (=ambas) | 4,868790 / 4,800413 / 4,763252 |
| seam-384 0 | normal | 0,233584 / 0,246186 / 0,247580 |
| triple-junction-384 0 | inicial (=ambas) | 0,043828 / 0,043721 / 0,041393 |
| arcs-192 .5 | normal, equivalência prática | 0,000615 / 0,000443 / 0,000181 |
| curved-stroke-192 .5 | resultado único | sem segundo colocado |

Em arcs384, final−normal do erro integrado é −0,119056 / −0,120938 /
−0,110956. A variância intra-pixel que desaparece com a integração
é +0,155369 / +0,102861 / +0,101650. Isso explica a inversão direta
em 2× e a preferência estável na grade comum. Score final 4→8× muda
+0,937238%, com último passo ~40,9% do anterior; margem muda −8,25%.
Evidência finita de estabilização, não prova de limite matemático.

**Limite principal:** arcs192 tem N<F<A<I em 2× e N<F<I<A em 4/8×.
Margem encolhe; score absoluto 4→8× ainda muda +1,81%, passo maior
que 2→4×. Em 8×→1×, ambas−normal difere em 52 pixels, delta máximo
0,09375 e soma absoluta 4,953125 níveis RGB; nenhum rótulo muda.
Classificação: equivalência prática, sem tolerância implementada.

Regret de área local/completa é zero em 8× nos seis casos. Em 4×,
arcs192 normal fica 0,0625 px² atrás de inicial/ambas no recorte do
render completo; demais casos têm regret zero. Isso preserva a
distinção dos antigos viewports com área exatamente igual.
Área, borda, falta de cobertura, intrusão, contato e topologia foram
comparados separadamente. Há trade-offs de intrusão em arcs384/
thin-neck e de média da silhueta na triple; não alegar melhoria de
toda medida. A ligação vetorial da triple continua comprovada e o
isolamento raster 4-connected não é ilha nova no vetor.

**191 testes Python passaram sem skips; 36/36 SVGs de produção
idênticos por hash**, sem regeneração. Nenhuma alteração em src/,
Rust, fitter, produção ou métrica; nenhum novo mecanismo de escolha.
Sem gate 54+12, 130 subtrechos, commit ou push.

### Menor próxima investigação

Caracterizar equivalência observacional e significado da margem
na grade nativa com os mesmos candidatos antes de propor abstensão
e ampliar. Não implementar voto, tolerância, veto, filtro ou peso
para salvar o ranking. A variante direta permanece rejeitada (C);
a hipótese integrada permanece experimental (B), sem expansão nesta
rodada. Restauração global de tangentes e álgebra P5/P1 encerradas.

Ferramenta nova: tools/splice_raster_integrated_audit.py. Evidências
em outputs/backend-investigation/splice-raster-integrated/report.json,
protocol.json e tables.md: todos os scores, mudanças absolutas/
relativas, margens, regrets por região, contatos e topologia.
Detalhes e conclusões em docs/experiments.md. Dirty state preservado.

## Checkpoint anterior — oracle RGB não aprovado por conflito de resolução (02/10)

Concluída a auditoria dos **mesmos 17 candidatos**, sem novo fit,
corte, variante, seletor ou alteração de pesos. MSE RGB fixa em
1/2/4/8× contra prepared repetida por blocos; segundo protocolo
com média exata dos renders ampliados para nativo, sem requantização.
Todos os scores, rankings, margens e métricas independentes estão em
outputs/backend-investigation/splice-raster-stability/tables.md e report.json.

**Decisão C: não expandir.** Em arcs-384, direto 2× escolhe normal,
cuja área incorreta local é 18,5 px² contra 15 da final: regret 3,5.
Nativo/4×/8× escolhem final. Após reduzir para nativo, final vence
em todas as escalas; isso é evidência condicional, não autorização
para alterar o protocolo depois de conhecer vencedores.

Causa quantitativa: MSE direta = MSE da média + variância interna
dos blocos. Em arcs-384 2×, final−normal é −0,119056 no termo da
média, +0,155369 na variância, saldo +0,036313. Reconstrução da
identidade nos 68 estados: erro máximo 2,8422e−14, não ruído numérico.

Ressalvas anteriores esclarecidas:

- **arcs-192:** sete pixels de uma unidade RGB não sustentam ganho.
  Ranking muda com escala/downsample; empate visual prático, não
  igualdade exata. Nenhuma regra de abstensão implementada.
- **arcs-384 nativo 16→19:** seis novos rótulos incorretos menos três
  corrigidos; mudança geométrica real sobre pixels antialiasados.
  Em cinco dos seis blocos o erro 8× melhora, em um piora. Não é
  meramente arredondamento nem melhora ponto a ponto universal.
- **triple:** o pixel 4× (887,886) já era azul; um vizinho perde a
  classificação azul, isolando-o na contagem de contatos laterais.
  Segmento até o componente principal tem zero cruzamento de
  contorno e continua azul no vetor. Não há ilha vetorial nova;
  franja preexistente continua diferente da referência. Borda média
  piora levemente apesar da área melhorar: não há unanimidade.
- **thin-neck/seam:** escolhas relevantes estáveis em todos os
  protocolos; thin-neck tem margens >4 RGB² e mantém ponte/topologia.
  Curved é controle de igualdade exata; falha antiga não resolvida.

120 representações existentes: **960/960 rankings iguais**, scores
exatamente iguais, 1440 comparações de renders RGB idênticas. Mesmos
subarcos físicos, não nova validação de find_splice_points. Normal
salvo fixo, variantes restauradas recuperadas do cache, zero refits.

**191 testes Python passaram sem skips (187 preservados + 4 novos).**
36/36 SVGs de produção idênticos por hash nas coleções existentes,
sem regeneração. Rust/fitter inalterados, suíte Rust não repetida.
Sem src/, gate 54+12, 130 subtrechos, commit ou push.

### Menor próxima hipótese, apenas se autorizada

Formalizar a observação do pixel nativo e avaliar escala comum
(cor integrada) como hipótese distinta da referência expandida
(subpixels constantes), primeiro nos mesmos dados. Não basta
implementar abstensão em arcs-192 para resolver a inversão material
de arcs-384. Não criar tolerância, voto, veto, peso ou exceção agora;
não ampliar o oracle e não integrar à produção.

Evidências complementares: splice-raster-representations/report.json
e splice-raster-pixels/report.json, sob outputs/backend-investigation/.
Registro completo desta rodada em docs/experiments.md.
As linhas de restauração global de tangentes e álgebra P5/P1
permanecem encerradas. Dirty state anterior preservado.

## Checkpoint anterior — oracle RGB acerta área, gate completo inconclusivo (02/10)

Concluída a escolha entre normal/inicial/final/ambas **já existentes**,
com MSE RGB fixa contra prepared.png, verificada igual à input.rgba
do backend. Render real completo em 1×; pesos iguais nos canais;
score na imagem inteira; desempate exato mantém normal. Não se
consultou área/borda para escolher. Nenhuma variante/fit/estimador novo.

| Caso | Escolha | Área local normal→escolhida em 8× (px²) | Regret de área |
| --- | --- | ---: | ---: |
| arcs-384 phase .5 | final | 18,859375→15,671875 | 0 |
| arcs-192 phase .5 | ambas | 42,031250→42,031250 | 0 |
| thin-neck-192 phase .5 | final (=ambas) | 25,390625→17,031250 | 0 |
| curved-stroke-192 phase .5 | normal (todos iguais) | 176,453125→176,453125 | 0 |
| seam-384 phase 0 | normal | 18,921875→18,921875 | 0 |
| triple-junction-384 phase 0 | inicial (=ambas) | 416,625000→416,203125 | 0 |

17 candidatos distintos após equivalência da geometria emitida e do
SVG inteiro: 4/4/2/1/4/2. Produzidos 17 renders nativos; controles,
SVGs e renders 4×/8× anteriores reutilizados, zero fit novo.
Regret de área local/completa zero em 4×/8×; pior máximo de borda
também sem regret. Borda média melhora em arcs384 e thin-neck.
Seam preservada sem exceção; curved não inventa diferença.
Ponte/contato do thin-neck continuam preservados.

**Ressalvas que impedem aprovação plena:**

1. Arcs192: a área/borda são iguais, mas o RGB composto difere em
   7 pixels nativos por no máximo uma unidade de canal. MSE prefere
   ambas por esse residual; não há ganho visual/geométrico independente
   demonstrado. Igualdade exata de imagem continua tendo score igual.
2. Triple: inicial recupera o componente azul de um pixel já visto
   no oracle anterior: 23→24 componentes em 4×; 32→32 em 8×, sem
   furo novo. Intrusão na diagonal aumenta 0,015625 px² em 8×.
   O score final acerta área, mas não garante topologia.
3. Arcs384: cor incorreta binária contra prepared em 1× piora
   16→19 pixels, apesar de MSE e área/borda ideal em 8× melhorarem.
   Não confundir melhor score com melhoria de todas as medidas.

**Decisão:** seleção pelo resultado é promissora para erro composto,
mas o gate completo está inconclusivo/não aprovado para expansão.
Não executar 54+12, 130 subtrechos nem promover escolha à produção.
Não empilhar pesos, tolerâncias, thresholds ou exceções.
O menor próximo passo é esclarecer as duas ressalvas de equivalência
composta e componente da triple usando os mesmos casos/candidatos,
antes de ampliar o oracle. A métrica não foi adaptada nesta rodada.

Restauração global de tangentes e álgebra P5/P1 continuam encerradas.
Nenhum estimador de tangente novo, regra geométrica ou seletor criado.

**187 testes Python sem skips; 36/36 SVGs idênticos por hash** nas
coleções existentes, sem regeneração. Rust/fitter inalterados; testes
Rust anteriores não repetidos. Sem commit/push, alterações em src/,
produção ou gate ampliado. Dirty state anterior preservado.

Arquivos novos: tools/splice_raster_oracle_audit.py e
tests/test_splice_raster_oracle_audit.py. Evidências em
outputs/backend-investigation/splice-raster-oracle/metric.json,
report.json, tables.md e diretórios individuais. O relatório guarda
todos os scores, regrets independentes, hashes, equivalências,
controles brutos/emitidos, bordas, contatos e mudanças topológicas.

## Checkpoint anterior — oracle de tangentes rejeitado como solução isolada (01/10)

Concluída a intervenção com **as mesmas amostras reduzidas e parâmetros
nativos**, restaurando somente a tangente inicial, final ou ambas.
A linha algébrica P5/P1 permanece encerrada; não houve nova análise de
a01/RHS/determinante nem seletor/reinserção.

Erro local composto contra referência, px² em 8×:

| Caso | Original | Seleção | Inicial antiga | Final antiga | Ambas antigas |
| --- | ---: | ---: | ---: | ---: | ---: |
| arcs-384 phase .5 | 17,781250 | 18,859375 | 18,953125 | 15,671875 | 20,359375 |
| arcs-192 phase .5 | 42,031250 | 42,031250 | 42,031250 | 42,031250 | 42,031250 |
| thin-neck-192 phase .5 | 18,281250 | 25,390625 | 25,390625 | 17,031250 | 17,031250 |
| curved-stroke-192 phase .5 | 169,140625 | 176,453125 | 176,453125 | 176,453125 | 176,453125 |
| seam-384 phase 0 | 26,562500 | 18,921875 | 23,375000 | 23,625000 | 27,765625 |
| triple-junction-384 phase 0 | 416,203125 | 416,625000 | 416,203125 | 416,625000 | 416,203125 |

**Conclusão:** tangentes afetam causalmente o resultado, mas restaurar
as originais não é solução geral. Em arcs384, both reduz ~77,44% da
diferença do path para o original, porém piora o erro composto em
1,5 px² versus seleção; final-only melhora. Em seam, both destrói
todo o ganho da seleção e acrescenta erro: +8,843750 px².
No curved-stroke as tangentes já eram preservadas, logo o oracle é B
exatamente. Em thin-neck apenas a final ajuda o subarco auditado,
sem alterar a ponte. Triple recupera o render original por interação
com a retração já existente, não recupera a curva bruta.

Invariância aprovada **somente para a intervenção no mesmo subarco e
mesmas amostras**: 120 representações (cinco origens × sentidos ×
colineares × seis casos), 360/360 renders oracle 8× iguais, máximo
desvio de controles 3,91e−14 px. Não é aprovação de find_splice_points.

Topologia/contato auditados em 4×/8×. Ponte do thin-neck preservada;
seu excesso preexistente de 42 px² no pescoço continua. Na triple,
4× recupera junto com A um componente azul de um pixel (24 contra
23 de B); em 8× todos têm 32. Sem furos novos, mas não chamar isso
de ausência absoluta de mudança topológica nem de triple resolvida.
Detalhamento de gaps, intrusões, contatos, áreas ocultas e perfis
está em experiments.md e no relatório experimental.

**Não avançar à Parte I (novos estimadores de tangente):** o requisito
de melhorar os regressivos sem estragar contrastes falhou. Não criar
exceções, threshold, proteção de endpoint ou regra end-only.
Não repetir álgebra P5/P1, que já está encerrada. Esta hipótese
isolada está encerrada/rejeitada; qualquer próxima investigação
precisa de um objetivo geométrico ligado à referência e à composição,
não de preservação automática do fit/tangente anterior. Nenhuma
correção está autorizada para produção por estes resultados.

Validação: **184 Python sem skips; 131 Rust + 2 doctests; 1 teste do
observador**. **36/36 SVGs idênticos por hash** nas coleções existentes,
sem regeneração nem gate 54+12. Nenhum src/, Rust, fitter, retração,
splice, curvature-back ou limite público alterado. Sem commit/push.

Novos arquivos: tools/splice_tangent_oracle_audit.py e
tests/test_splice_tangent_oracle_audit.py. Dados em
outputs/backend-investigation/splice-tangent-oracle/report.json,
tables.md e diretórios individuais (controles, perfis, topologia,
SVGs/renders, cache de observações). A/B reutilizados e renders
confirmados iguais aos salvos; dirty state anterior mantido.

## Checkpoint anterior — termo tangente × parâmetro localizado; linha encerrada (01/10)

Concluída a localização do pequeno termo misto em
`arcs-384-phase0.5_c4_s10`, usando exclusivamente os quatro estados já
salvos de P5, P1 e P5+P1. **Zero novos fits, renders, leave-one-outs,
pares ou casos**. O 2×2 anterior não foi reexecutado.

Interação explícita relevante nos coeficientes: **a01 e b0**. a11/b1 não
têm interação; a00 fica no arredondamento (~2e−16). A parametrização muda
os pesos Bernstein e os resíduos em relação aos endpoints; a tangente
continua entrando na mesma projeção linear. Não surgiu uma nova decisão
do fitter nem uma nova mudança de mecanismo.

Para a diferença conhecida P5+P1 − P1 − P5, em px no eixo de C2:

| Origem | Contribuição |
| --- | ---: |
| Interação explícita nos coeficientes de A | +0,000054199326 |
| Interação explícita nos coeficientes de b | −0,000047209771 |
| Resposta não linear com coeficientes aditivos | −0,000087384478 |
| **Total** | **−0,000080394923** |

As correções explícitas A/b usam atribuição simétrica; o terceiro termo
é calculado com a interação dos coeficientes removida, não um resíduo
atribuído ao último canal. Na parcela de A, a01 explica tudo acima do
arredondamento: +0,000016791898 pelo numerador e +0,000037407428 pelo
determinante. Na parcela de b, somente b0 contribui.

**Distribuição exige distinguir duas medidas:** em cada conjunto o termo
misto dos somatórios está distribuído pelos 11/10 apoios interiores, com
maior peso em P2/P3/P4 (57–73% da soma dos módulos, conforme o canal).
Já a diferença dos coeficientes entre os conjuntos é dominada pelo termo
de P5 que deixa de existir (>99,98% da soma dos módulos em a01/b0).
Isso não localiza todo o efeito final de C2 em P5: a resposta não linear
depende do sistema completo. Nenhuma remoção adicional foi testada.

O efeito de 8,04e−5 px é **1,13e10 vezes** o maior erro de reconstrução
(7,11e−15 px). Cálculo com 80 dígitos nos coeficientes salvos difere do
cálculo usual em apenas 5,66e−16 px. É um efeito pequeno e real, não ruído.

**Esta linha de decomposição está encerrada.** O pequeno termo está
explicado pela dependência já conhecida de pesos/resíduos em t e pela
solução A⁻¹b. Não há próximo microexperimento algébrico indicado nem
correção a promover. As checagens propostas nos checkpoints anteriores
desta linha foram realizadas; não retomá-las como trabalho pendente.
A investigação geométrica mais ampla não foi reaberta nesta rodada.

Passaram **180 testes Python sem skips** (178 existentes + dois novos).
**36/36 SVGs preservados**, conferidos por hash na baseline e nas duas
coleções de produção já salvas, sem regeneração. Rust/fitter intactos;
os testes Rust anteriores não foram repetidos. Sem gate 54+12, commit
ou push; nenhuma alteração em src/, produção ou thresholds.

Novos arquivos: `tools/splice_pair_mixed_audit.py` e
`tests/test_splice_pair_mixed_audit.py`. Dados em
`outputs/backend-investigation/splice-pair-mixed/report.json` e `tables.md`:
sistemas, controles reconstruídos, somatórios por amostra, contrafactuais,
Shapley, conferência de precisão e hashes. Documentos atualizados e dirty
state anterior preservado.

## Checkpoint anterior — canais algébricos de C2 em P5/P1 (01/10)

Concluída a decomposição dos sistemas salvos de `arcs-384-phase0.5_c4_s10`,
com t original congelado. **Zero novos fits ou renders**; a retomada após
interrupção aproveitou as leituras e os cálculos exploratórios já feitos.
O 2×2 anterior não foi repetido. Treze estados salvos tiveram sistemas,
inversas, soluções e controles reconstruídos: maior diferença `7,11e−15 px`.

Usando média das duas ordens de substituição (Shapley), deslocamentos de
C2 no eixo fixo do handle final:

| Estado | Matriz A | RHS b | Total (px) |
| --- | ---: | ---: | ---: |
| Sem P1, com P5 | +0,968981724 | −0,343286445 | +0,625695279 |
| Sem P1 e P5 | +0,900917970 | −0,325598325 | +0,575319645 |
| Diferença sem/com P5 | −0,068063754 | +0,017688120 | −0,050375634 |

Toda a contribuição significativa de A vem de **a01**. As diagonais ficam
iguais geometricamente; a00 tem apenas diferença de arredondamento de
`2,22e−16`, e a11 não muda. A rotação também muda b0, gerando compensação.
As interações A×b são `−0,049907909` e `−0,046113279 px`; a média simétrica
já distribui metade para cada canal, portanto não somá-las novamente.

Em beta=(a00*b1−a01*b0)/(a00*a11−a01²), a mudança de a01 aumenta o
numerador e reduz o determinante. Ambos aumentam beta. Na decomposição
simétrica, cerca de 70–71% da contribuição de a01 passa pelo determinante.
Os sistemas continuam bem condicionados; não é uma singularidade.

**Precisão necessária sobre P5:** retirá-lo aumenta o módulo de
∂beta/∂a01 de `18,062624` para `19,634353`, mas diminui a perturbação
efetiva de a01 e b0 provocada pela mesma rotação de 4,07°. A resposta
total à rotação **cai**, de `0,625695` para `0,575320 px`.
A sensibilidade angular local também cai, de `8,784064` para
`8,110468 px/rad`. Maior sensibilidade ao coeficiente não significa maior
sensibilidade à rotação nem evidência de defeito geométrico.

Toda a diferença `−0,050375634 px` está explicada pelos sistemas 2×2.
Não existe resíduo causal não explicado nesta decomposição; não foi
proposta correção, proteção de tangente, threshold ou score.

**Menor próximo experimento, opcional:** aplicar a mesma decomposição
algébrica aos estados **T0P1 → T1P1** já salvos de P1 e P5+P1, para localizar
em A, b ou no cancelamento entre ambos o pequeno termo tangente×parâmetro
`−0,000080395 px`. Reutilizar a ferramenta com esses pares de estados;
nenhum fit, render ou repetição do experimento anterior é necessário.
O objetivo desta rodada está fechado; essa checagem trata outro contexto
de parametrização, sem transformar sensibilidade em critério de qualidade.

**178 testes Python passaram, sem skips** (174 existentes + quatro novos).
Conferidos por hash os 36 SVGs da baseline e as duas coleções de produção
salvas na rodada anterior: **36/36 preservados**. Não houve nova execução
de produção. Rust/fitter não mudaram; os resultados anteriores de
131 Rust + 2 doctests + 1 observador não foram reexecutados nesta rodada.

Novos arquivos: `tools/splice_pair_algebra_audit.py` e
`tests/test_splice_pair_algebra_audit.py`. Relatório completo e tabelas:
`outputs/backend-investigation/splice-pair-algebra/report.json` e
`tables.md`. Documentação atualizada, dirty state anterior preservado.
Sem alterações em src/, produção, Rust, tangentes, parametrização;
sem gate 54+12, commit ou push.

## Checkpoint anterior — tangentes × parâmetros em P5/P1 (01/10)

Rodada 2×2 concluída **somente em arcs-384-phase0.5, contorno 4,
segmento 10, par P5/P1**. A inspeção inicial não encontrou resultados
fatoriais concluídos pela execução interrompida. Reutilizados seis fits
salvos, cobrindo oito dos doze estados lógicos por equivalência exata;
apenas quatro fits cruzados novos. Nenhum segundo par ou gate 54+12.

**Causa dominante: mudança da tangente inicial, acoplada à matriz dos
pontos restantes.** Ao remover P1, P2 passa a definir essa direção:
rotação `+0,071077474 rad`. A mesma rotação ocorre com e sem P5, mas
produz respostas diferentes porque os sistemas least-squares diferem.
A tangente final não muda; mesmo assim C2 muda pelo termo cruzado.

Na direção fixa do handle final, a interação das remoções é
`+0,001243783 px` em T0/P0 e **−0,048746211 px** em T1/P1.
Os módulos anteriores escondiam essa inversão de sentido.
A diferença assinada `−0,049989993 px` se decompõe em:

- tangentes: `−0,050375634 px`;
- parâmetros: `+0,000466036 px` (compensação parcial);
- interação tangente×parâmetro: `−0,000080395 px`.

P1 encurta a polilinha em `0,014946641 px`; a normalização por seu
comprimento total distribui Δt por todos os apoios interiores restantes.
O maior |Δt| é `0,000364396`, em P2. A causalidade vem dos fits cruzados
e dos termos C/X, não apenas desse tamanho de Δt. P5 sozinho não muda
tangentes e seu maior |Δt| é somente `5,23e−9`.

Nenhum fallback, Newton, split ou retração foi acionado. Há troca discreta
da amostra que define a tangente; nos sistemas observados, a resposta é
algébrica, bem condicionada, sem troca de ramo do ajustador. Não foi feita
uma varredura de interpolação entre esses estados.

**Menor próximo experimento, se continuarmos:** usar somente as matrizes
já salvas de P1 e P5+P1, com P0, para separar a resposta de C2 causada por
ΔC01 daquela causada por ΔX0. Dois sistemas contrafactuais por remoção:
C novo/X antigo e C antigo/X novo, confrontados com T0P0/T1P0 existentes.
Isso quantifica eventual cancelamento entre os dois canais da rotação,
sem novos fits/render, nova regra, proteção de ponto ou expansão da coorte.
Não repetir o 2×2, que já responde ao objetivo desta rodada.

Passaram **174 testes Python sem skips, 131 Rust + 2 doctests e 1 teste
do observador**. **36/36 SVGs retidos e frescos idênticos** à baseline.
Todos os doze estados preservam cobertura e topologia locais em 4×/8×;
isso não é aprovação geométrica global nem proposta de correção.

Artefatos em `outputs/backend-investigation/splice-pair-factorial/`:
`report.json` contém controles, direções, perfis, áreas, parâmetros e termos
por amostra; `summary.json` omite apenas os vetores longos de perfil;
`cross-observations.json` e SVGs/PNGs guardam os quatro cruzamentos novos.
Os demais renders são referenciados, não duplicados. Verificação de
produção: `splice-factorial-production-audit/report.json`.

Nesta rodada: nova ferramenta `tools/splice_pair_factorial_audit.py`,
quatro testes em `tests/test_splice_pair_factorial_audit.py` e estes dois
documentos. Alterações anteriores preservadas. Nenhuma mudança em src/,
Rust, produção, splice/curvature/retract, inserção ou limite de 100.
Sem regra, threshold, commit ou push.

## Checkpoint anterior — interação de pares no least-squares (29/09)

Rodada concluída: **17 pares congelados + 6 contrastes com fit normal**,
reutilizando A/B/C e os leave-one-out salvos. Sem nova regra ou correção.
Novos D, curvas previstas por soma dos controles e guards são separados.

Em arcs 384, P5/P9 se compensam parcialmente: soma prevê
delta_alpha `(+0,015810;+0,001157)`, mas D dá
`(+0,014009;+0,008805) px`. Interação:
`(−0,001802;+0,007648) px`; máximo contínuo no mesmo t entre
D e cúbica prevista `0,003676912 px`. A matriz continua bem
condicionada, até melhora: `2,891586 → 2,776430`.

A causa é observável e exata:
`I=(C−Cp−Cq)^−1(Cq delta_p+Cp delta_q)`.
C/X perdem termos aditivamente, mas a inversa muda. Os pesos explícitos
continuam 1; influência/compensação não são scores de qualidade.
A interação de área é `+0,017947 px²`, incluindo a não linearidade
da própria integral de área; erro composto de D piora `+0,093750 px²`.
Compensar controles não garante restaurar a referência.

Pares próximos/distantes, alinhados/opostos e alta/baixa influência
foram comparados em arcs 384/192, thin-neck, curved-stroke e triple-junction.
Distância sozinha não explica interação; a coorte não isola causalmente
proximidade de t/resíduos/leverage. Arcs 192 continua com alterações ocultas.

O fit normal do par P5/P1 muda interação de C1/C2 de
`0,002628/0,001244` para `0,020793/0,048746 px`.
T0 e chords mudam; isso é separado do peso puro. Na triple-junction,
há fallback preexistente em duas remoções conjuntas: resultado real e
solução formal estão separados, sem corrigir guard/retração.
Nenhum input normal desta rodada acionou Newton ou split.

**Menor próximo experimento:** só três novos estados B/C/D do par
arcs 384 P5/P1: tangentes originais congeladas com t nativo já salvo.
Reutilizar os contrastes congelado/normal para separar contribuição
de t com T fixo e de T nesse contexto, sem presumir aditividade entre
essas duas mudanças. Não formular seletor, threshold ou nova regra.

Passaram **170 Python sem skips, 131 Rust + 2 doctests e 1 teste
do observador**. **36/36 SVGs retidos e frescos** idênticos à baseline.
Artefatos: `splice-pair-weight/report.json` (perfis),
`summary.json` (dados compactos) e `splice-pair-production-audit/report.json`,
em outputs/backend-investigation/. Cobertura/topologia dos 94 recortes
estáveis em 4×/8×; isso não garante boa geometria nem é gate global.

Somente ferramenta/testes novos e documentação mudaram. Nenhum Rust,
src/, produção, threshold, splice/curvature/retract, inserção adaptativa
ou limite de 100 mudou. Sem 54+12, commit ou push.

## Checkpoint anterior — peso puro com tangentes/t congelados (29/09)

A rodada solicitada foi concluída sem nova regra. Reutilizados os estados
anteriores, observados **102 leave-one-out + 154 reinserções individuais**
nos dois arcs e quatro contraexemplos localizados. Endpoints, tangentes,
ordem e t comuns ficam exatos; a sonda auxiliar não roda fit automático
com overrides. C/X e delta_alpha conferem com subtração/adição dos termos
de cada observação.

Em arcs 384, remover a amostra causal de 9,22% agora move C1/C2 apenas
`0,012582/0,007568 px`: rank **11/12**, leverage `0,055863`.
Sua importância anterior era principalmente na tangente, não no peso puro.
Os maiores apoios têm influência semelhante, mas efeitos opostos na
referência: P5 piora `+0,359375 px²`, P9 melhora `−0,328125 px²`.
Ranking de sensibilidade não é ranking de qualidade.

Arcs 192 confirma acoplamento global sem ser cópia escalada de 384.
As 17 remoções não mudam o erro de cor composto, apesar de alterarem
controles/path; sobreposição oculta alterações de máscara. Reinserir
num conjunto reduzido não é inverso de retirar do completo: em 384,
P1 pode até mover controles no mesmo sentido nas duas operações.

Thin-neck, curved-stroke e seam também refutam influência como utilidade.
A triple-junction tem uma exceção: retirar P4 aciona o guard de determinante
existente; solução matemática formal e fallback real estão separados.
Retirar P1/P2/P3 muda o fit bruto, mas a retração existente elimina a
diferença antes do SVG. Não ajustar nenhum desses mecanismos neste gate.

**Menor próximo experimento:** somente um novo estado de arcs 384:
remoção conjunta dos dois apoios comparáveis com forças opostas (P5/P9
como identificação diagnóstica), mantendo T/t. Comparar com os LOO
salvos para medir compensação/não aditividade, controles e perfil
assinado contra a polilinha física, antes do painter. Não criar seletor,
threshold, exceção por índice ou ampliar para 54+12.

Passaram **164 Python, sem skips**, incluindo as 36 integrações opcionais,
**131 Rust + 2 doctests e 1 teste do observador**. SVGs retidos e execução
fresca: **36/36 idênticos** à baseline. Cobertura/topologia dos 274
recortes preservadas em 4×/8×; não confundir com validação global.
Dados: `splice-frozen-weight/report.json`; perfis `influence.svg/png`
por caso; checagem `splice-frozen-production-audit/report.json`,
todos em outputs/backend-investigation/.

Nenhuma correção/promoção, alteração de src/ ou Rust de produção,
gate experimental 54+12, commit ou push. A oscilação preexistente
do VTracer bruto continua questão separada, sem investigação nesta rodada.

## Checkpoint anterior — apoio anterior e tangentes do fit (29/09)

A investigação da amostra anterior foi concluída sem nova regra. Em arcs
384, o primeiro vértice omitido é o 1, entre eventos 0 e 2: local
`(21,828125; 0,828125)`, arco normalizado `0,092207`. Removê-lo muda a
tangente inicial de `−0,392828` para `−0,321751 rad`. A amostra de 75%
da lacuna recupera a direção terminal, mas não a inicial.

A mudança da tangente entra na matriz de mínimos quadrados e desloca
**ambos** os controles: no contraste C→E, corrigir só a direção inicial
move C1/C2 em `0,822453/0,373470 px`; t sozinho move
`0,028066/0,002841 px`; peso sozinho, `0,096880/0,009089 px`. Os efeitos
são acoplados, não aditivos. Nenhum dos 122 estados aciona split,
Newton/reparametrização, fallback ou limite de 100 pontos.

Recolocar as duas amostras aproxima o fit do original, mas troca retração
por excesso: E tem `+1,516133 px²` antes e `+0,212593 px²` na lacuna;
erro coral final sobe de `17,781250` para `19,562500 px²`. Não é solução.
A varredura física foi suave, com mudanças de derivada nos vértices,
sem decisão discreta. O mesmo mecanismo de tangente ocorre em arcs 192,
mas os dois trechos não são cópias escaladas da mesma curva.

**Próximo experimento mínimo:** congelar tangentes originais e t dos
pontos comuns; retirar uma única observação **interior** anterior à
lacuna e observar somente C/X e comprimentos dos handles. O apoio
restante explica por que E ainda difere de A. Não formular seletor,
threshold ou regra de preservação a partir desta rodada.

Passaram 120 testes Python (156 total, 36 opcionais ignorados), 131
Rust, 2 doctests e 1 teste novo do observador. Os 36 SVGs anteriores
seguem exatos; uma execução fresca completa também coincidiu nos 36.
Ressalva: a primeira checagem abortou numa saída oscilante do VTracer
bruto do cubo; a evidência divergente foi conservada, preparado/final
eram exatos. Não inferir determinismo do bruto nem abrir essa questão
independente nesta rodada. Detalhes em experiments.md, seção “Amostra
anterior à lacuna”, e relatórios `splice-pre-gap-fit` /
`splice-pre-gap-production-audit`.

Sem gate experimental 54+12, promoção a produção, alterações em src/
ou Rust de produção, commit ou push.

## Checkpoint anterior — decomposição causal de arcs (29/09)

A rodada de decomposição foi concluída, com os 24 estados já salvos dos
dois casos em 4×/8×. Os SVGs finais a 8× foram reproduzidos exatamente;
somente a cúbica investigada muda. Demais comandos, subpaths, fills,
transforms e paths vizinhos seguem iguais entre estados.

Em `arcs-384/fase0,5`, reinserir a amostra de 75% recupera quase toda
a lacuna: diferença geométrica ~0,0063 px e área assinada −0,0059 px².
Ainda ficam **−2,8583 px² antes da lacuna**, na mesma cúbica. C1/C2
mudam globalmente. Em 8×, o ganho de cor composto de 2,921875 px² vem
de 0,015625 da lacuna e **2,90625 do restante**. Não é efeito de
outro path: o coral é o último, e remover cada camada anterior deixa
seu render local idêntico.

Em `arcs-192/fase0,5`, a seleção inicial altera 11,921875 px² do path
quase branco; 11,90625 ficam sem diferença RGB final. O azul posterior
cobre a mudança: 8,171875 px² sob pixels opacos e 3,75 sob cobertura
parcial. Nos últimos, o contraste de um nível entre os brancos é quase
todo suprimido pelo antialias/arredondamento. Alterar o fill só no
diagnóstico expõe os 3,75 px² parciais; mover o alvo para o fim da
pilha expõe a máscara alterada. A ordem e o contraste explicam a
ocultação. Nonzero↔evenodd não muda os renders.

**Próximo experimento mínimo:** ablar uma das amostras removidas antes
da lacuna de arcs 384, com eventos fixos, e medir como o apoio desloca
C1/C2, a lacuna e o trecho anterior. Auditar toda a cúbica e sua
exposição. Ainda não há seletor/threshold novo sustentado pelos dados.

Passaram 114 testes Python (150 casos na suíte, 36 opcionais ignorados),
131 Rust e 2 doctests. **36 SVGs de produção byte a byte idênticos**.
Não foi executado gate experimental 54+12. Produção e Rust intactos;
sem commit/push. Detalhes em [experiments.md](experiments.md), seção
“Decomposição causal de arcs”.

## Checkpoint anterior — perfil assinado da lacuna (29/09)

A sonda experimental agora mede 201 posições por lacuna física, com
deslocamento assinado para fora/dentro da cor-alvo, distância à referência
vetorial e raster 8×, fidelidade à polilinha e exposição no SVG composto.
O sinal foi verificado sob inversão da tangente e nas 40 representações
salvas de quatro contornos; não depende do sentido do percurso.

O `thin-neck-192/fase0,5` piora porque a seleção desloca para dentro uma
borda antes quase equilibrada (distância média vetorial −0,001→−0,380 px).
A `seam-384/fase0` melhora porque já tinha excesso e a seleção o reduz
(+0,252→+0,127 px), embora afaste o fit da polilinha original.
`curved-stroke-192/fase0,5` ganha um excesso longo; recolocar a amostra
central o reduz, mas não corrige o excesso do fit original. `arcs-192`
mostra mudança geométrica quase toda escondida por outra camada.

Essas observações **não autorizam uma regra ainda**: dois thin-neck em
384 px respondem de formas opostas conforme a fase; o perfil local de
`arcs-384` pode voltar ao original enquanto a área composta muda. Não
foi rodado gate experimental 54+12 nem alterada a produção. Passaram
146 testes Python (36 opcionais ignorados), 131 Rust e 2 doctests; os
36 SVGs de produção continuam byte a byte iguais à baseline.

O experimento seguinte de decompor lacuna, resto da cúbica, sobreposição
e fill em `arcs-384`/`arcs-192` foi concluído no checkpoint acima.
Não criar threshold ou seletor com base somente na média assinada.
Dados e contraexemplos do perfil em
[experiments.md](experiments.md), seção “Perfil assinado da lacuna”.

## Incrementos concluídos

Foi criado um comparador automático para avaliar uma imagem com os dois fluxos:

1. gerar um SVG diretamente com o VTracer;
2. gerar outro SVG com o pipeline completo do ChromaPath;
3. preservar também a etapa preparada, antes da simplificação final das cores;
4. contar caminhos, cores de preenchimento e tamanho dos três arquivos;
5. salvar os resultados lado a lado em `outputs/`;
6. apresentar um relatório curto no terminal.

Essa ferramenta é destinada ao desenvolvimento. O fluxo principal continua
simples, recebendo somente a imagem e produzindo o SVG final.

O comparador também foi executado sobre os quatro casos locais. A linha de base
com caminhos, cores e tamanho foi registrada em `docs/experiments.md`.

A primeira tolerância adaptativa também foi implementada. Ela escolheu Delta E
1 para o cubo, 7 para Perflex e Mickey e 8 para a vaca, produzindo arquivos
idênticos aos quatro resultados anteriormente aprovados.

A primeira limpeza adaptativa de pequenas regiões também foi concluída. Em um
par controlado de mascotes limpo e ruidoso, ambos terminaram com 17 caminhos e
cinco cores. A regra só atua quando encontra um fundo uniforme e evidência
suficiente de resíduos, preservando a versão limpa sem alterações.

A proteção de detalhes separados também ganhou um caso reproduzível. Três
losangos pequenos e alinhados foram mantidos enquanto 14 resíduos aleatórios
foram descartados; os SVGs limpo e ruidoso ficaram idênticos.

Um terceiro caso protege uma única estrela irregular pela relação de forma,
posição e cor com o objeto principal. As versões limpa e ruidosa também ficaram
idênticas byte por byte.

## Próximo incremento

A primeira rodada de geometria foi concluída sem alterar o comportamento do
produto. O [ensaio](geometry.md) tem 24 entradas controladas e seis ajustes.
Comprimento 10 reduz 25,8% dos segmentos no total, mas piora alguns detalhes
locais; união de curvas a 60 cria uma franja adicional e foi rejeitada como
padrão geral. Não implementar uma regra por resolução ou número de cores com
base apenas nesses resultados. Os 37 testes passaram e os 36 SVGs da comparação
anterior ficaram byte a byte iguais. Detalhes em [experimentos](experiments.md).

O diagnóstico da franja subpixel também foi concluído. Nas seis entradas de
`seam`, o raster preparado é idêntico à entrada e o SVG preparado é idêntico
ao final. O coral indevido nasce no tracing e depende da filtragem do backend:
`filter_speckle` 1, 2 e 4 preservam o problema; 0 remove o coral, mas multiplica
caminhos/cores e mantém outros resíduos. Mudar precisão, diferença de camadas
ou hierarquia não resolveu. Normalizar misturas na borda externa também foi
testado e rejeitado por piorar silhuetas e diagonais. Não repetir essas trocas
como se fossem correções ainda não testadas.

**Investigação interna concluída em 08/09: causa confirmada, categoria B.**

O pacote Python 0.6.15 usa núcleo Rust 0.6.12 e visioncortex 0.8.10. Em
`runner.rs::patch_good`, filtro positivo também rejeita faixas finas cujo
perímetro é igual à área, mesmo que tenham centenas de pixels. Em
`BuilderImpl::stage_2`, a escolha global por cor e `merge_cluster_into` fundem
a faixa inteira ao vizinho. A cadeia observada foi 304→608 pixels→coral.
A franja já existe no mapa segmentado, antes das curvas.

Dois patches isolados foram testados nas 24 geometrias e rejeitados: preferir
vizinho sólido mantém a franja; preferir maior contato reduz o defeito, mas piora
pontas/diagonais (até 6 px de erro máximo). Não promover nenhum deles ao produto.

A alpha 1.0.0a3 também foi avaliada separadamente: o frontend clássico mantém
a franja; watershed zera o coral externo, mas muda outras geometrias e transforma
o fundo transparente do cubo em preto opaco. **Não migrar automaticamente.**
Zerar o coral não eliminou todas as faixas intermediárias da borda.

**Divisão espacial testada em 08/09: melhora parcial, ainda rejeitada.**

A sonda agora consegue repartir uma folha rejeitada entre destinos locais,
com cobertura completa e verificação de caminhos de quatro vizinhos até o destino.
Foram comparados geodésico, contato 3×3 e geodésico restrito a regiões maiores
que `filter_speckle²` (`local-long`). A última opção foi a mais conservadora:
mantém exatamente os 12 casos de pontas/diagonais e zera o coral indevido no
mapa segmentado das seis seams. Não está pronta para produção.

Dois bloqueios foram confirmados:

- `thin-neck-96-phase0`: todos os candidatos apagam uma ponte legítima, passando
  de uma região azul conectada para duas. A vaca também perde a continuidade de
  contornos finos. **Cada trecho ligado ao destino não garante conectividade
  do desenho.** A proteção por área, sozinha, não distingue faixa de linha.
- Mesmo com a segmentação sem coral externo, o spline conservador reintroduz
  5,0625 / 10,0625 / 20,125 px² nas fases 0,5. A ablação com contornos pixel,
  mantendo as máscaras RGBA idênticas, dá zero. Não adotar modo pixel como solução.

**Proteção de traços testada em 09/09: pontes e barreiras fechadas recuperadas,
mas contornos abertos continuam sendo perdidos. Não aprovada.**

Foram comparados quatro vetos que cancelam a divisão inteira e retomam o merge
original: mesmo ID em lados opostos com alcance 1; alcance 2; alcance 2 incluindo
diagonais; e alcance 2 axial aceitando também IDs distintos de cor exatamente
igual (`local-guard-barrier`). Não houve retuning de cores ou curvas.

O último foi o melhor compromisso: preserva a ponte `thin-neck-96-phase0` e os
dois `curved-stroke-192` byte a byte como o controle, recupera as orelhas da vaca
e mantém coral zero na segmentação das seis seams. Os 12 casos de pontas/diagonais
permanecem exatos. Mas perde trechos abertos das laterais da vaca e ainda reprova
10 dos 54 casos controlados. Incluem linhas, junções e um contorno de 384px;
os três resíduos pós-spline e uma piora da silhueta de arcs também permanecem.
O veto diagonal tem menos reprovações por contagem, porém devolve quase toda a
franja (80,75/162/324 px² no SVG), portanto não é uma alternativa melhor.

**Continuidade aberta investigada em 09–10/09: ganhos locais confirmados,
com nova piora da silhueta; ainda não aprovada.**

A vaca perdia trechos porque seus apoios finos eram excluídos da lista de
destinos sólidos. Nas linhas, quatro pixels transferidos antes ao fundo
alteravam sua média inteira e invertiam a decisão sobre bordas de centenas de
pixels. Uma ablação somente dessa transferência confirmou a causalidade.
Não é o Delta E do pós-processamento, e não deve ser corrigido por ele.

Foram comparados `chain`, `ring`, `open`, `ribbon2` e `ribbon`. `ring` protege
barreiras fechadas; `ribbon` acrescenta um veto para origens alongadas (4:1 por
segundos momentos) cujo destino original tem poucos pixels interiores.
Recupera as duas laterais medidas da vaca (535 pixels cinza antes perdidos,
agora zero) e deixa o SVG de thin-lines-384-phase0.5 idêntico ao controle.
Mas o erro máximo da silhueta das seams sobe de 0,7071 para 1,25/1,75/3 px.
Coral segmentado continua zero, e no SVG resta 5,375/10,3125/20,625 px².
O gate passou de 10 para 6 reprovações, sem aprovação. Não selecionar pelo total.

**Ablação e geometria do apoio concluídas em 10/09; documentação de retomada
finalizada em 14/09. Dois candidatos novos, ambos ainda reprovados.**

As oito combinações dos vetos 196→499, 273→502 e 1024→502 foram testadas.
Retirar somente 196 zera o coral, mas piora o erro máximo para 3 px; retirar os
três reproduz `barrier`, com máximo 0,7071 px e coral 10,0625 px². Há efeitos
entre decisões: não escolher um veto isolado apenas porque ele zera a franja.

`support` exige alongamento 4:1 do destino; `union`, da união origem/destino.
Ambos corrigem a deformação das seis seams, mantêm linhas, laterais da vaca,
ponte de 96px e contornos de 192px. Os 12 SVGs brutos anteriores ficam idênticos
a `ribbon`, incluindo os 535 pixels cinza recuperados nas ROIs da vaca.
Mas as três fixtures de junção em fase 0,5 perdem parte da diagonal e pioram
componentes no render. Ambos reprovam **9/54**, contra 6/54 de `ribbon`.
Ainda restam 5,0625/10,0625/20,125 px² de coral no SVG das seams fase 0,5.
PCA global do apoio ou da união não comprova continuidade no contato.

**Próximo trabalho exato: decompor a regressão das junções antes de testar
proteção local por trecho, em vez de outro veto global da origem inteira.**

1. Ler `experiments.md`, seção “Ablação dos vetos e geometria do apoio”, e
   `tools/backend_probe/README.md`, seção de continuidade. Relatórios finais:
   `continuity-{geometry,counterexamples,stress,regressions}`, `continuity-context`,
   `continuity-ablation-final` e `continuity-final-audit.json`, todos em
   `outputs/backend-investigation`. Não repetir a ablação da seam como hipótese nova.
2. Usar a sonda `target-continuity-candidates/wasm32-wasip1/release/chromapath-backend-probe.wasm`.
   O quinto patch é `visioncortex-0.8.10-continuity.patch`, depois dos quatro
   anteriores. A reconstrução offline está em `continuity-source-check`.
   Manter `barrier`, `ribbon`, `support` e `union` como comparadores, não produção.
3. Instrumentar/ablar a cadeia de triple-junction-192-phase0.5: 500→739
   (continuação vertical preservada), 272→501 (topo perpendicular), e o estado
   posterior 739→501. O contexto já registra geometrias diferentes em `support`
   e `union`, mas não prova qual transferência causa cada perda na diagonal.
   A ROI central `junction` não perde cobertura; medir a ROI `diagonal` e
   componentes, sem confundi-las. IDs continuam exclusivos do diagnóstico.
4. Só então formular um critério mínimo para o **trecho de contato**: comparar
   proteção parcial com veto integral, permitindo repartir o restante da faixa.
   Manter cobertura e ligação de quatro vizinhos, e verificar conectividade do
   desenho separadamente. Não reduzir o fator 4, acrescentar tolerância de cor,
   aumentar raio global ou preservar indiscriminadamente apoios em L/U.
5. Exigir vaca, linhas, ponte de 96px, contornos de 192px, seam positiva e os
   54 casos + 12 imagens anteriores. Os 36 SVGs de produção devem seguir exatos.
   `support`/`union` falham em arcs-192-phase0; três seams fase 0,5;
   thin-neck-192-phase0.5; três triple-junction fase 0,5; curved-stroke-384-phase0.
   Não relaxar o gate nem escolher pela contagem total de reprovações.
6. Não abrir ajuste de spline enquanto essa partição causa regressão de
   detalhes/cobertura/silhueta. Depois, se passar, limitar a investigação a
   contornos compartilhados/âncoras. Não usar preenchimento compensatório,
   Delta E, modo pixel como solução, watershed ou troca de backend.
7. Não integrar sem passar na franja **do SVG**, topologia, cobertura local,
   silhueta, limpeza e detalhes. Se exigir reescrita ampla, delimitar outro
   incremento antes de fazê-la. Sem commit ou push automático.

A suíte atual tem **86 testes aprovados com Rust/Node habilitados** (21 testes
opcionais de integração; sem as ferramentas, 65 passam e 21 são ignorados).
Os **36 SVGs de produção seguem byte a byte iguais**. Suíte verde valida as
ferramentas e controles; o gate de aceitação do candidato continua vermelho.
Nenhum arquivo de produção foi alterado. Os patches e ferramentas experimentais
não devem ser conectados ao produto. Não houve commit ou push automático.

### Atualização da investigação — 16/09

O plano acima descreve o checkpoint de 14/09. A ablação das junções e as duas
proteções parciais (`anchor` e `contact-run`) foram concluídas em experimento.
`contact-run` recuperou as três diagonais de junção, mas perdeu cobertura local
e piorou a silhueta em `curved-stroke-192-phase0.5`; `anchor` foi pior.
Ainda não existe candidato aprovado para produção.

A perda nova foi isolada na origem diagnóstica 262. Vetar **essa** divisão
restaura exatamente o SVG/RGBA de `union`; vetar a operação posterior 552 não
muda o resultado. Na primeira partição, o pixel de ponta 5883 vai ao fundo 2.
Reatribuir só esse pixel ao destino protegido 323 recupera a cobertura local e
o máximo da silhueta; reatribuir ao apoio fino 552 recupera a cobertura local,
mas não o máximo. Na junção 501, a proteção do segundo pixel de contato é
necessária para manter a diagonal. IDs são apenas diagnósticos da fixture.

A regra experimental `contact-tip` reassocia uma parte residual de **um único
pixel** ao único trecho protegido adjacente. Nos 54 casos ela atuou uma vez,
recuperou a curva de 192px e manteve as três junções. Nos 12 casos reais ficou
idêntica a `contact-run`; os 36 SVGs de produção continuam byte a byte iguais.
Fonte Rust reconstruído offline (52/52 arquivos iguais), cobertura e ligação
confirmadas. Relatórios e auditoria estão em `junction-loss-final`,
`junction-tip-{geometry,counterexamples,stress,regressions}` e
`junction-tip-final-audit-20260916.json`, sob `outputs/backend-investigation`.
Detalhes e números em [experiments.md](experiments.md), seção de 16/09.
**116 testes passaram com todas as integrações WASI habilitadas.**

**Gate continua vermelho: 6/54.** Falham `arcs-192-phase0`, as três seams
fase 0,5 por coral residual **no SVG** e topologia renderizada,
`thin-neck-192-phase0.5` e `curved-stroke-384-phase0`. Os testes verdes e a
melhoria de 7→6 reprovações não autorizam integrar o patch.

**Próximo trabalho delimitado:** estudar apenas por que a segmentação sem
coral das seams ainda produz 5,0625/10,0625/20,125px² de coral no SVG, sem
abrir ajustes globais do spline. Usar contornos compartilhados e âncoras
mensuráveis como hipóteses locais; antes de qualquer candidato, verificar se
melhora as três seams sem degradar arcs, thin-neck, curved-stroke-384, pontas,
diagonais, vaca, os 54 controlados e os 12 reais. Manter `contact-tip` apenas
como comparador experimental; nada em `src/`, `main.py` ou dependências muda.
Sem commit/push automático.

### Checkpoint posterior — contorno e SVG das seams (16/09)

A investigação delimitada acima foi **concluída em experimento**. A máscara
segmentada segue limpa; o coral inferior nasce primeiro em
`PathSimplify::remove_staircase`, que transforma em diagonal um degrau de 1px
entre duas retas longas do recorte branco. A curva Bézier cria separadamente
uma ilhota superior porque deixa de ancorar uma quina curta ainda presente no
path suavizado. O coral é a camada de fundo exposta pela sobreposição de
contornos gerados independentemente; não voltou à segmentação. A ordem das
três camadas foi confirmada e `limit_penalties`, suavização e `fill-rule` não
são a primeira causa da faixa inferior.

O patch **somente experimental** `visioncortex-0.8.10-seam-contours.patch`
preserva apenas degraus entre trechos paralelos relativamente longos de
recortes e acrescenta âncoras geométricas curtas no ajuste Bézier. A
combinação zera a franja das três seams, corrige sua topologia renderizada e
não altera a segmentação. Gate completo: **3 reprovações em 54**, contra 6
do `contact-tip` e 7 do `contact-run`. Os três casos restantes são
`arcs-192-phase0`, `thin-neck-192-phase0.5` e `curved-stroke-384-phase0`;
os SVGs nesses casos são idênticos aos de `contact-tip`, logo **não são o
mesmo mecanismo das seams**. Uma regra menos restrita foi rejeitada após
degradar detalhes e o robô real. Na forma combinada, 11/12 renders reais
ficaram idênticos; na vaca, só 7 pixels de antialias mudaram de tom. Os 36
SVGs de produção seguem byte a byte iguais à baseline; 116 testes Python,
123 unitários Rust e 2 doctests passaram, e a fonte reconstruída coincidiu
em 52/52 arquivos. Resultados e limites estão em [experiments.md](experiments.md),
seção “Continuação em 16/09 — de máscara limpa a SVG com coral nas seams”, e
nos relatórios `seam-*` sob `outputs/backend-investigation`.
Com as flags diagnósticas desligadas, SVG bruto e máscara reproduziram
exatamente o `contact-tip` anterior nos 66 casos observados.

**Checkpoint posterior — três perdas residuais (16/09):** a ablação causal
localizou a primeira divergência de cada caso em uma divisão de região
rejeitada, mas as consequências não são iguais. Em `arcs`, 7/17 pixels azuis
antialias passam ao branco; em `thin-neck`, duas pontas escurecidas melhoram a
ponte mas mudam o ajuste Bézier do círculo direito; na curva de 384 px, 8/20
pixels passam ao azul, e a pequena reprovação final surge na interação dessa
geometria com os fills simplificados e o render — a simplificação não altera
paths. Vetar a divisão inteira restaura os SVGs de controle byte a byte nos
três casos, porém destrói o ganho de cobertura do `thin-neck`.

Uma hipótese de reassociação pela cor original do pixel, **somente entre um
destino neutro e um colorido**, corrigiu `arcs` e a cobertura da curva de
384 px e manteve as três seams corrigidas. A versão irrestrita foi rejeitada
por criar ilhas coral nas seams. Gate da versão restrita: **1/54 reprovado**,
`thin-neck-192-phase0.5`. Mesmo assim, ela piorou seis medições perante o
candidato anterior, alterou 4/12 renders reais (cubo, robô limpo/sua cópia e
vaca), e os limiares cromáticos ainda são hipótese. O reparo de uma ponta só
do `thin-neck` restaura o máximo da silhueta, mas perde 4,125 px² da ponte;
não é regra geral. Portanto **nenhuma dessas regras está pronta para
produção**. Os 116 testes Python, 123 testes + 2 doctests Rust, build WASM,
66 saídas anteriores com flags desligadas e 36 SVGs de produção exatos à
baseline passaram. Veja a seção “Três perdas residuais” de
[experiments.md](experiments.md) e os relatórios `residual-*`.

**Checkpoint anterior — investigação exclusiva do thin-neck (17/09):**
a cadeia causal está fechada. A ponta muda a fase dos cortes acumulados ao
redor do círculo. Na parte inferior, uma amostra de subdivisão vira âncora
de uma cúbica com somente três amostras; a tangente muda, os controles se
cruzam e `retract_handles` recolhe ambos ao mesmo ponto. Os pontos inferiores
da máscara/polígono não mudaram. Não é simplesmente mistura de cores nem
uma cúbica atravessando indevidamente a quina da ponte.

O patch **isolado** `visioncortex-0.8.10-neck-fit.patch` adiciona trace do fit
e três ablações. `support-join` perde área na junção e foi rejeitada;
`support-back` melhora o alvo mas atua em quinas demais. A candidata
`junction-back` desloca apenas o corte de subdivisão problemático para um
vértice original anterior, quando termina numa aresta entre duas quinas
côncavas preservadas. Não altera partição, máscara, pontos suavizados,
cores, proteção das seams ou produção. Nenhum ID/coordenada do caso entra
na regra. Ativação: `prepare.py --neck-fit`, `probe(...,
fit_variant="junction-back")`; build registrada em `target-neck-fit`.

No alvo: ponte sem área faltante; máximo do círculo `0.790569 → 0.707107 px`
em 4×; máximo global `0.75 px`; um componente azul, nenhum furo. A melhora
permanece em 8×/16×. Gate ampliado com `contact-tip` + proteções das seams,
**sem ativar a regra cromática anterior**: 52/54 aprovados; apenas as duas
falhas antigas fora do alvo permanecem. Em relação a essa combinação,
52/54 SVGs e 11/12 renders reais são exatos. Limites que impedem promoção:
`thin-neck-384-phase0.5` aumenta divergência total em `1.1875 px²` apesar de
preservar máximo/cobertura/topologia; Mickey muda 57 pixels (34 com diferença
RGB >8) numa curva interna estreita, sem referência vetorial para provar ganho.
Não confundir este 2/54 com o 1/54 do modo cromático anterior: os modos não
foram combinados nesta rodada.

Validação: 120 testes Python (116 anteriores +4), 128 testes Rust +2
doctests, build e fonte reconstruída verificados; 66 SVG/RGBA anteriores
exatos com flags desligadas; 36 SVGs de produção idênticos. Evidência e
coordenadas diagnósticas: seção de 17/09 em `experiments.md` e relatórios
`neck-fit-final-review`, `neck-fit-junction`, `neck-junction-full`,
`neck-junction-real`, `neck-fit-rebuilt-check` sob `outputs/backend-investigation`.

**Checkpoint anterior — estabilidade de `junction-back` (17/09):** a
regressão de **1,1875 px²** pertence a `thin-neck-384-phase0.5`. No alvo 192,
a cúbica terminal gira menos do que a continuação da curva anterior sugere
(0,212 contra 0,486 rad projetados); no 384, ela já gira o suficiente (0,247
contra 0,203 rad). Mickey também satisfazia a regra ampla, mas o corte
retrocedia seis amostras num detalhe curto; 34 pixels RGB >8 mudavam sem ganho
demonstrado. O erro do fit sobre as amostras, isoladamente, **não** discrimina
os casos: diminui no 384 que piora perante a referência.

O refinamento experimental `curvature-back` exige um déficit de giro terminal
coerente com o arco anterior, sem limiar de fixture, nome, cor, ID ou
coordenada. No alvo ele produz o mesmo SVG de `junction-back`, círculo com
máximo **0,707 px**, ponte íntegra, um componente e nenhum furo. No 384 e no
Mickey preserva exatamente o SVG pré-`junction-back`. Em 54 controlados, só o
alvo difere do comparador anterior; todas as seis variações de `thin-neck` e
as seams foram auditadas. Os 12 SVGs reais são iguais ao comparador anterior.
O gate estrito ainda reprova **2/54** por `arcs-192-phase0` e
`curved-stroke-384-phase0`, problemas independentes e anteriores. Testes:
**121 Python, 130 Rust e 2 doctests**; 66 casos com flags desligadas e 36
SVGs de produção idênticos. Patch aditivo e reconstrução offline verificados.
Detalhes e números em [experiments.md](experiments.md), seção “Estabilidade de
`junction-back` no thin-neck e no Mickey”; relatórios `junction-curvature-*`
em `outputs/backend-investigation`.

**Decisão:** o critério refinado parece generalizável no conjunto medido,
mas permanece **somente experimental**. Próximo incremento antes de qualquer
promoção: acrescentar contraprovas de junções reais/sintéticas com giro
terminal insuficiente e suficiente, inclusive mudança do ponto inicial e
inversão do percurso no pipeline completo. A invariância da fórmula local
sob translação/rotação/escala/reversão foi testada, mas não garante a
invariância de suavização e cortes. Repetir o gate completo se o critério
mudar. Não reabrir nesta linha as causas independentes de `arcs`/curva 384,
nem misturar a regra cromática anterior. Produção intacta; sem commit/push.

**Checkpoint atual — pares de lacunas curvas (25/09):** medimos os intervalos
entre eventos preservados nos 130 subtrechos já catalogados e fizemos
ablações de **uma** amostra física em 16 subtrechos diagnósticos, com dez
confirmações a 8×. Não há regra nova. No thin-neck 192/fase0,5, a lacuna
de 13,16 px gira 0,292 rad e a seleção inicial piora a cor classificada
na borda de 18,28 para **25,39 px²**; amostra em 25/50/75% do arco reduz
para 21,05/18,80/**17,11 px²**. No curved-stroke 192/fase0,5, o centro
da lacuna ajuda mais, mas uma única amostra ainda não volta ao original.
Em arcs 384/fase0,5, várias posições ajudam. São posições úteis
**diferentes**, não uma receita de ponto médio.

As contraprovas são decisivas: seam 384/fase0 melhora a referência ao
*remover* amostras (26,56→18,92 px²) e cada reinserção medida a piora,
embora melhore o fit físico; curved-stroke 96/fase0 mantém 54,83 px²
de cor errada apesar de giro/desvio da corda semelhantes a positivos;
arcs 192/fase0,5 perde 11,92 px² no path mas 11,91 px² ficam ocultos
por outra camada. Thin-neck 96/fase0,5 quase não muda, 192 piora muito,
384/fase0 melhora e 384/fase0,5 é ambíguo. Comprimento, giro, razão
arco/corda, sagitta, escala e número de pontos **não** separam sozinhos
os casos; uma métrica de fit sem exposição também é insuficiente.

Os mesmos quatro intervalos físicos de thin-neck, arcs, curved-stroke e
seam corresponderam nas **40/40 representações** de cinco inícios × dois
sentidos, com medidas iguais até arredondamento; inserções collineares
também preservaram a lacuna-alvo. Isso não declara o SVG invariante.
A referência 384px foi auditada respeitando `viewBox`; saídas preliminares
com recorte incorreto foram descartadas. Passaram **143 Python**
(36 integrações opcionais ignoradas), **131 Rust**, **2 doctests**;
**36/36 SVGs de produção** permanecem exatos.

**Próximo experimento mínimo:** medir o perfil **assinado** de erro do
Bézier ao longo de cada lacuna, orientação do preenchimento e erro local
já existente na borda, contrastando pares geometricamente próximos com
destinos visuais opostos. Procurar uma propriedade geométrica anterior à
pintura que indique quando preservar uma amostra; se não houver separação,
não criar seletor. Não reabrir a faixa ciano adaptativa nem executar gate
54+12 sem uma candidata. Relatórios e limites em [experiments.md](experiments.md),
seção “Pares de lacunas curvas”. Produção intacta; sem commit/push.

**Checkpoint anterior — regressão da seleção inicial (25/09):** a sonda isolou
`thin-neck-192-phase0.5:c1:s16` como perda **visível no SVG composto**, já
presente antes de qualquer ponto adaptativo. O fit original usa 17 vértices;
a seleção por picos/contatos usa seis e omite o ombro curvo após o último
evento obrigatório. Um ponto físico omitido, `(61,48)` no SVG, recolocado
sozinho reduz o erro de referência e recupera a borda azul. A 8×, a seleção
perde 7,2344 px² de azul frente ao original e aumenta a área de classe
errada frente à referência de 18,9063 para 26,0313 px²; recolocar o ponto
reduz esta última para 17,7969 px². `retract_handles` não age neste trecho,
o fill/painter não encobre a diferença e o path completo conserva um
componente/zero furos. Um ponto vizinho também recupera a borda: o resgate
não identifica um índice único para virar regra. Caudas semelhantes em seam
e arcs podem melhorar ou não produzir diferença visível; o giro da cauda,
sozinho, não é critério suficiente. O mesmo ponto foi identificado nas dez
representações salvas e sua omissão resistiu a 16 inserções collineares
exatas; isso **não** prova invariância do SVG final.

**Próximo experimento mínimo:** ampliar somente o contraste entre intervalos
curvos sem amostra interna que ficam expostos após fill e intervalos
geométricos parecidos que são benignos ou encobertos. Medir qualidade do
fit e cobertura composta antes de propor qualquer regra de evento. Não
reabrir a inserção adaptativa ciano nesta linha; ela permanece separada.
Não executar gate 54+12 antes de uma candidata fundamentada. A sonda,
resultados, limites e contraprovas estão em [experiments.md](experiments.md),
seção “Regressão visível da seleção inicial”. Passaram **140 Python**
(36 integrações opcionais ignoradas), **131 Rust**, **2 doctests**; os
**36 SVGs de produção** permanecem byte a byte iguais à baseline. Nada foi
promovido nem commitado.

**Checkpoint anterior — subtrecho versus SVG composto (25/09):**
três vizinhanças foram reconstruídas na sonda com paths adjacentes, fill e
ordem reais: seam 192, triple-junction 384 e detalhe longo de
`small-regions-clean`. A sonda reproduz `retract_handles` e coincide com
todos os controles Rust gravados dos três casos. Na seam, o ponto adaptativo
retira **1282 px² de coral exposto** e não abre fresta no contato; a aparente
perda de contato do traço cru não é um defeito do SVG preenchido. Na triple,
a grande diferença do fit cru é quase toda neutralizada pela retração dos
handles: o SVG final difere do original em só **0,125 px²** na ROI a 4×,
sem mudança topológica demonstrada. No detalhe real, a seleção inicial é
quase toda encoberta, mas os pontos adaptativos expõem **17,625 px²** de
ciano novo sobre borda antes branca; a imagem preparada não apresenta ciano
nesses pixels a 8×. É uma intrusão visível localizada, não prova de
problema geral em todos os 130 subtrechos.

**Próximo incremento:** para estudar especificamente a seleção inicial,
escolher uma das perdas iniciais já catalogadas que sobreviva à retração e
à pintura, e decompor apenas essa vizinhança original→eventos. Separar esse
mecanismo da intrusão adaptativa do detalhe real. Não criar regra ou score
agora, nem executar o gate experimental 54+12 antes de haver candidata.
**140 Python** (36 integrações opcionais ignoradas), **131 Rust**, **2
doctests** e **36/36 SVGs de produção** exatos à baseline. Produção e Rust
de produção intactos; sem commit/push. Dados e limitações em
[experiments.md](experiments.md), seção “Subtrecho isolado versus SVG
composto”.

**Checkpoint anterior — divergência máximo × cobertura (25/09):**
a auditoria separou original, eventos iniciais e pontos adaptativos nos
**130 subtrechos**, com máximo/média/RMS/percentis e área lateral contínua,
controles/curvatura, raster independente, contato e ablação de posição.
Dos **23** estados finais com raster local pior que o original, **20** já
partiam de seleção inicial de eventos pior e só **3** ficaram piores por
uma etapa adaptativa após um estado inicial melhor. A seleção inicial
piorou 78/130; a adaptação piorou 10/130 contra seu próprio início, mas
frequentemente recuperou a perda inicial. Em **18/130**, o máximo melhorou
mais de 0,01 px enquanto o raster final piorou; em **19/130**, o máximo
melhorou e a média do desvio aumentou. Não atribuir tudo a “ponto extra”.

**Mecanismos demonstrados:** na seam 192, um ponto reduz a grande barriga
e o raster **4574→316**, mas o ponto de contato fica a **0,790** em vez de
**0,065 px** da curva. Na triple-junction 384, o primeiro ponto melhora
máximo/raster, porém afasta o contato **0,024→3,237 px**; o segundo melhora
o máximo **4,449→3,947 px** e piora o raster **4306→4466**. No trecho
real longo, o primeiro ponto baixa o máximo **0,960→0,943 px** mas eleva
erro médio **0,288→0,338 px**, desvio do lado oposto e raster
**1613→1878**. Mickey mostra dependência da *posição* do ponto: no mesmo
vão, uma posição testada melhora a cobertura e a posição registrada a
piora ligeiramente. No inclined-neck regressivo, a perda começa na seleção
inicial; os pontos adaptativos reduzem-na, sem voltar ao original.

Máscaras contextuais de **um subtrecho** não encontraram quebra de
conectividade/furo nem afinamento do corredor central nos `thin-neck` e
`inclined-neck` 192 testados. O subtrecho regressivo do segundo fica no
círculo esquerdo, não na ponte. Essas máscaras, a distância de contato e
o raster de traço **não são SVGs completos**; em imagem real, diferença
contra a polilinha salva não equivale automaticamente a pior fidelidade
visual. Ablações no mesmo intervalo indicaram posição importante, uma
troca para duas curvas na seam em uma posição e nenhuma posição segura
amostrada para o primeiro ponto do detalhe real. Não há custo ou threshold
novo.

**Decisão/próximo incremento:** manter tudo experimental. Reconstruir
somente a vizinhança multi-contorno da seam, triple e detalhe real com
curvas adjacentes, verificando cobertura preenchida, contato e erro
distribuído antes/depois de cada ponto. Primeiro confirmar se a perda de
contato do traço isolado persiste após fill/sobreposição; depois avaliar
qual informação independente poderia vetar uma troca ruim, sem criar já
um score composto. Não executar ainda o gate SVG 54+12 nem promover a
regra. Diagnóstico físico direto/inverso: zero diferenças nos 130 conjuntos
de pontos; diferenças de controles retos não mudaram o lugar geométrico
além de `2,3e-13 px`. **137 Python, 131 Rust, 2 doctests** passaram;
**36 SVGs de produção idênticos**. Detalhes em [experiments.md](experiments.md),
seção “Por que melhorar o máximo pode piorar cobertura”. Sem commit/push.

**Checkpoint anterior — eventos + adaptação + validação independente
(24/09):** a combinação de eventos físicos obrigatórios e amostras
adaptativas foi auditada em **130 subtrechos** dos 54 controlados + 12
imagens reais. O erro contínuo do fit escolheu pontos; um raster de traço
local a 4× mediu perda/adição somente depois, sem influenciar a escolha.
Com todos os eventos (128 viáveis no orçamento experimental 80), a área
raster melhorou/piorou/empatou em **24/7/97**. Extremos+contato com ponto
médio adaptativo cobriu os 130, mas deu **44/72/14**. Uma segunda sonda
ofereceu também cada vértice omitido como ponto **opcional**, preservando
extremos+contato: **83/23/24** no raster, erro contínuo melhor/pior em
**95/2**, máximo **37 amostras**. Ela preserva seam, melhora a
`triple-junction` 384 e cabe nos dois subtrechos de 82 vértices usando
31/29 amostras, mas piora junções/curvas reais (`inclined-neck`, detalhes
limpos e uma curva do Mickey). Checagens a 8× confirmaram tanto ganhos
quanto perdas. A métrica de seleção isolada não é gate de qualidade.

Os eventos e primeiro ponto adaptativo foram equivalentes em **457 contornos
× dez representações** (cinco origens, dois sentidos); o proxy de contato
com contornos vizinhos também foi equivalente nos 130. Um desempate por
índice da lista nos vãos iguais foi corrigido **somente na sonda** usando
a posição física: os 130 conjuntos de amostras finais agora coincidem
direto/inverso. Isso não prova invariância de Bézier/fill/SVG.

**Decisão:** nenhuma variante está pronta para SVG experimental completo,
quanto menos produção. As **23 perdas raster independentes** já reprovam o
candidato mais forte; não mascará-las com thresholds ou com o nome dos
fixtures. **Próximo incremento mínimo:** investigar os casos onde uma
amostra diminui erro máximo mas aumenta perda/adição ou prejudica contato;
buscar um critério geométrico/topológico independente que proteja junções
sem retirar a amostra necessária na seam. Os dois trechos de 82 sugerem
vértices redundantes para o fit local, mas ainda requerem prova de
silhueta/topologia e eventual divisão real antes de qualquer promoção.
Somente uma candidata sem essas contraprovas deve passar ao gate de SVGs,
renders, componentes/furos dos 54+12. Produção e parâmetros públicos
intactos. Passaram **135 Python, 131 Rust, 2 doctests**; **36 SVGs de
produção idênticos**. Detalhes em [experiments.md](experiments.md), seção
“Eventos restritos, pontos adaptativos e validação independente”. Sem
commit/push.

**Checkpoint anterior — eventos e orçamento (24/09):** a sonda avaliou
130 subtrechos dos 54 controlados + 12 reais, com taxonomia física, classes
de eventos, ablação individual nas seams/`triple-junction` e orçamentos
totais 8/24/48/80. A explicação causal mudou: o canto principal da seam
**e** o da junção são necessários. Na seam 192, amostrar uma vez a longa
lateral desloca o controle que extravasa e reduz erro **15,19→0,76 px**;
na junção 384, acrescentar uma amostra à cauda reta desloca outro controle
e piora **4,01→9,62 px**. Assim, a regressão não é simplesmente “eventos
demais”: forçar pontos uniformes em toda curva também é prejudicial.

Nenhuma classe simples de evento passou. “Somente extremos de giro” sem
preenchimento piorou 62/130 trechos; “somente contato” também falhou. Com
todos os eventos e 24 pontos fixos, 34/101 trechos viáveis pioraram.
Dois `curved-stroke-384` possuem 82 vértices não collineares e não cabem
no orçamento 80, embora uma grade sem eventos tenha erro local próximo ao
original. Não há divisão natural validada para eles. A auditoria física
sob inserções equivalentes e 457 contornos × dez representações não encontrou
divergência nas classes comparáveis; o contato entre contornos ainda precisa
de auditoria própria.

Um **piloto de orçamento**, com todos os vértices ainda preservados, só
aceitou pontos adicionais quando o erro geométrico medido caiu. Nos 128
trechos que cabem em 80, as seis seams resegmentadas melhoraram e as três
junções regressivas mantiveram o erro; máximo final **73 pontos**. Mas a
ausência de piora na mesma métrica usada para aceitar é esperada por
construção. Não valida silhueta preenchida/topologia, não escolhe eventos
mínimos e deixa os dois longos fora. **Não é candidata pronta ao gate 54+12.**

**Próximo incremento mínimo:** cruzar ablação de eventos físicos com
preenchimento adaptativo em junções de várias escalas e imagens reais,
avaliando com uma medida independente e cobertura/topologia local. Investigar
os dois trechos de 82 pontos para separar amostras redundantes de uma
necessidade real de mais de um Bézier. Exigir invariância do proxy de contato
com outros contornos antes de usá-lo como regra. Só uma candidata que passe
esses bloqueios deve gerar SVGs completos para o gate 54+12. Produção,
`find_splice_points`, `curvature-back`, `flo_curves` e `retract_handles`
intactos. Detalhes em [experiments.md](experiments.md), seção “Taxonomia e
ablação de eventos com orçamento finito”. Passaram **133 Python, 131 Rust e
2 doctests**; as 12 imagens de produção foram reprocessadas e os **36 SVGs
permanecem idênticos**. Sem commit/push.

**Checkpoint anterior — entrada canônica do fit (24/09):** a sonda
experimental equalizou a amostragem por comprimento de arco, preservando
todos os vértices não collineares. Nos 29 subtrechos, quatro distribuições
exatamente equivalentes produziram a mesma entrada e o mesmo fit; nos 457
contornos dos 54 controlados + 12 reais, dez representações deram zero
diferenças da entrada. Isso resolve a dependência das inserções de pontos
**na entrada**, não a assimetria do fit sob inversão (até 1,166 px).

As seams de 192/384 melhoraram muito (na esquerda de 192, 15,187 px original
para 0,874/1,015/1,010 px nas três densidades). Porém junções legítimas
pioraram: `triple-junction-384-phase0:c3:s10` foi de 4,01 para até 9,83 px.
Em 96 px, a seam ainda ficou em torno de 3,2 px. **Não há regra geral
aprovada.** Preservar todo pequeno vértice também ultrapassa o limite de
100 pontos: 179/457 contornos fechados já o fazem na grade nominal de 24.
Uma sonda separada confirmou que com 101 pontos o último cai num bloco
unitário descartado e com 102 há duas curvas; o `visioncortex` consome só a
primeira. Não modificar esse limite nem o fitter nesta etapa.

**Próximo incremento mínimo:** pesquisar uma definição geométrica/topológica
*seletiva* de evento obrigatório que retenha a quina da seam sem sobrepesar
as junções genuínas; tratar junto o orçamento de amostras e a fronteira de
blocos. Exigir melhora simultânea de seams e `triple-junction`, estabilidade
sob direção e cobertura local antes de sequer gerar uma candidata integrada
para o gate 54+12, silhueta/topologia. Nenhum seletor, custo ou threshold
novo foi aprovado. `curvature-back`, `retract_handles`, `arcs` e
`curved-stroke` não foram ajustados. Produção e parâmetros públicos intactos.
Passaram 131 Python, 131 Rust e 2 doctests; **36 SVGs de produção exatos**.
Detalhes em [experiments.md](experiments.md), seção “Entrada canônica por
arco e fronteira de 100 pontos”. Sem commit/push.

**Checkpoint anterior — reamostragem física do ajuste (23/09):** 29
subtrechos representativos (seams, `thin-neck`, `triple-junction`, Mickey,
curvas e imagens reais) geraram 330 ajustes em ambos os sentidos. Das 292
variantes de polilinha exata, a maior diferença física foi `5,7e-14 px`;
nos 457 contornos dos 54+12 casos, o comprimento de arco normalizado `s`
coincidiu nas dez representações. Os eventos de maior giro não mudaram de
ponto nem de `s` nas 234 perturbações exatas.

Para uma **curva fixa**, erro máximo bidirecional e normalizado por arco foi
estável (`≤5,7e-15 px` de variação); 512→1024 amostras mudaram o máximo
em até `0,00252 px`. Já o Bézier **recalculado** mudou até **30,41 px** sem
mudança de polilinha; 64/234 perturbações exatas mudaram mais de 1 px. Na
seam de 192 px, amostrar a lateral longa reduziu o erro de **15,19 para
0,74 px**; inserir a mesma quantidade de pontos só no chanfro curto manteve
**15,19 px**. Direção da tangente e canto físico não mudaram; o comprimento
do primeiro controle caiu de 50,67 para 2,53 px no caso que melhorou.

A causa é a dependência do `flo_curves` das amostras presentes no ajuste
por mínimos quadrados e na checagem de erro. Há outro limite discreto de
**100 pontos por bloco**: vaca 63→125 e `curved-stroke` 53→105 passaram de
uma para duas curvas em oito variantes; o uso somente da primeira curva
pelo `visioncortex` foi distinguido do fit completo. `retract_handles` não
foi acionado nem alterado nesta sonda.

Nos ajustes originais, as seams ficaram em **0,0946–0,1022** de erro bruto
dividido pelo arco, versus máximo **0,0516** nos 5.822 trechos canônicos
com ≥3 amostras. Mas a mesma seam deixa de ser outlier quando o fitter
recebe amostras adicionais na lateral. Logo a métrica física é estável
**para avaliar uma curva dada**, não ainda como custo de partição independente
da amostragem. A normalização pela menor aresta segue rejeitada; o
desbaste que remove cantos mudou a própria geometria em até 12,25 px e
não conta como teste de invariância.

**Próximo incremento mínimo:** experimentar apenas na sonda um ajuste com
amostragem equalizada por arco **que preserve os vértices de evento**;
analisar à parte a transição de blocos de 100 pontos. Comparar primeiro
seams, triple-junction, vaca e Cubo mágico. Não criar ainda custo global ou
novo seletor; não misturar a assimetria independente de `retract_handles`.
Produção intacta. Evidências em [experiments.md](experiments.md), seção
“Reamostragem do mesmo subtrecho físico”.
Validação: **129 Python, 131 Rust e 2 doctests** passaram; a produção
reprocessou 12 imagens reais e manteve **36 SVGs byte a byte idênticos**.
O experimento não gerou SVG, portanto ainda não há gate novo de
silhueta/topologia que autorize integrar uma regra.

**Checkpoint anterior — triagem de evento local circular (23/09):** o
descritor físico de cada vértice (posição, módulo do giro, arestas adjacentes)
foi equivalente nas dez representações dos 457 contornos dos 54 casos
controlados e 12 reais: **zero divergências** após tratar dois contornos
degenerados com giro indefinido. Isso valida o descritor como insumo possível,
**não** uma nova escolha de cortes. O escore `|giro| × contraste de arestas`
não distingue sozinho os chanfros: 101 vértices de 29 casos têm escore >=40,
inclusive junções legítimas. O número 40 não é threshold proposto.

A razão “desvio da curva à polilinha / menor aresta” é 5,11/10,74/22,00 nos
três chanfros esquerdos das seams resegmentadas, contra máximo 0,132 nos 814
tripletos canônicos. Mas, entre todos os 5.822 segmentos canônicos com três
ou mais amostras, **oito** ultrapassam 1 em `triple-junction`, `vaca` e
`Cubo mágico` (máximo 2,72). A menor aresta pode refletir apenas a densidade
de amostragem, logo o limite unitário não é uma regra global segura. Nenhum
novo seletor foi implementado; não há novo gate de render a atribuir a esta
triagem. `lex` e `max-turn` continuam reprovados pelo gate anterior.

**Próximo incremento mínimo:** medir desvio por subtrecho em densidades
diferentes do mesmo contorno e verificar qual evento físico deve separar a
curva, antes de formular uma partição circular e seu custo de complexidade.
Só um seletor real que preserve os cortes físicos sob dez representações e
melhore o alvo sem regressões deve entrar no gate 54+12, silhueta/topologia,
testes e 36 SVGs. Tratar a assimetria posterior de `retract_handles`
separadamente. Produção e `curvature-back` não mudaram. Detalhes em
[experiments.md](experiments.md), seção “Triagem de evento local circular”.
Auditoria reproduzível em `tools/splice_local_event_audit.py`: **126 Python,
131 Rust e 2 doctests** passaram; a comparação refeita confirmou **36 SVGs
de produção idênticos**. O controle salvo com flags desligadas permanece
66/66 SVGs/RGBA exato. Nenhum candidato novo chegou ao gate de render.

**Checkpoint anterior — qualidade dos cortes e direção (23/09):** os dois
cortes brutos perdidos em cada seam fase 0,5 separam chanfros de 1,414 px de
laterais de 75/151/303 px. O seletor antigo produz duas retas ajustadas
exatamente; as âncoras invariantes misturam cada par em uma cúbica de três
amostras. A razão entre arestas sobe para 53/107/214 e o Bézier esquerdo
desvia **7,23/15,19/31,11 px** da borda, apesar de passar a ≤0,04 px das
amostras. Arco/corda permanece perto de 1 e o giro fica em 45° sem inflexão:
essas medidas sozinhas não reconhecem o defeito. Uma âncora posterior restaura
o corte direito, mas não o esquerdo; por isso o SVG final das variantes tem
sete cortes, embora a seleção bruta tenha caído de oito para seis.

Nos 66 casos salvos (54 controlados, 12 reais), foram examinados 8.857
segmentos canônicos, incluindo 814 tripletos: neles, a maior razão entre
arestas foi 3,61 e o maior desvio da curva à polilinha foi 0,371 px. A
diferença sustenta investigar qualidade de ajuste e desequilíbrio de escala
entre arestas, **sem** transformá-los agora em threshold ou custo global.

A reversão foi localizada separadamente: nos traces diretos de seam,
`thin-neck` e Mickey, polígono, amostras, cortes e arcos são equivalentes. O
ajuste Bézier **bruto** descreve a mesma curva geométrica nos dois sentidos;
a primeira divergência real ocorre em `retract_handles`, que compara sinais
dos ângulos `DAB`/`ABC` de forma dirigida e recolhe um lado diferente após
inversão. Na seam de 192 px isso troca qual chanfro recebe uma cúbica com
~15 px de desvio. Uma ablação que inverteu só o winding dos mesmos caminhos
produziu zero pixels diferentes nos três casos; fill não explica a primeira
divergência ali.

**Próximos experimentos mínimos, separados:** (1) avaliar candidatos a
corte no ciclo por evento de direção/escala e pelo desvio dirigido do Bézier
à polilinha, contrastando com curvas legítimas, densidades e escalas antes
de propor uma partição global; (2) estudar uma proteção de controles
simétrica à reversão como problema independente. Não ajustar
`curvature-back` para compensar nenhum dos dois.

Nada foi integrado. A auditoria cobriu os 54+12 traces; passaram 124 Python,
131 Rust e 2 doctests. Os 54+12 SVGs canônicos salvos e 66 controles sem a
nova flag continuam exatos; a produção foi verificada novamente: **36 SVGs
idênticos**. Detalhes e métricas em [experiments.md](experiments.md), seção
“Qualidade dos cortes das seams e reversão do fit”. As falhas independentes
`arcs-192-phase0` e `curved-stroke-384-phase0` permanecem. Sem commit/push.

**Checkpoint anterior — cortes circulares (23/09):** a dependência foi
localizada dentro de `find_splice_points`: sinal inicial especial, acumulador
começando no índice zero, reset após cada corte e fallback por `0`/`len/2`.
Numa auditoria de 457 contornos × dez representações dos 66 casos, o seletor
atual muda os cortes físicos em 327 contornos. Duas variantes com início e
direção canônicos eliminam essa dependência (0/457 instáveis), mas alteram
respectivamente 194 e 168 contornos em relação ao canônico aprovado. Uma
terceira variante de transições de sinal também é invariante, porém altera 320
contornos e não preserva dois cortes críticos das seams; ficou só offline.

As variantes `lex` e `max-turn` foram renderizadas nos 54 controlados e 12
reais. Ambas **reprovam**: somente 26/54 e 30/54 renders controlados exatos,
48/54 topologias exatas, apenas 1/12 real idêntico e sete falhas cada no gate.
As três seams de fase 0,5 perdem dois cortes, voltam a exibir coral e chegam a
30,5 px de erro máximo de silhueta em 384. Mickey e outros detalhes reais
também mudam. No `thin-neck-192-phase0.5`, ponte/topologia são mantidas,
mas 340 pixels diferentes ficam fora da ROI da junção; não é ganho líquido.

Um teste direto em Rust confirmou cortes físicos equivalentes em 30/30
combinações de thin-neck, seam e Mickey com cinco inícios e duas direções.
Mesmo assim, somente 15/30 renders são exatos: os percursos invertidos ainda
mudam o fit/fill. Isso é um mecanismo **posterior aos cortes**, que não deve
ser disfarçado com ajustes de `curvature-back`.

**Decisão:** nenhuma seleção nova está pronta. O próximo incremento técnico
é instrumentar o contorno das seams que perde exatamente dois cortes,
comparando arcos, tangentes, controles e erro de ajuste antes/depois. A menor
hipótese a testar é uma partição circular guiada por eventos geométricos e
qualidade do fit, sem âncora arbitrária nem threshold novo. Tratar a
dependência de direção do fit/fill separadamente. Repetir dez representações,
54 controlados, 12 reais e gates completos antes de cogitar integração.

Validação de isolamento: 122 Python (com integrações), 131 Rust, 2 doctests,
66 saídas sem flags exatas, 54+12 canônicos exatos e 36 SVGs de produção
idênticos. Detalhes em [experiments.md](experiments.md), seção “Cortes
circulares”. Não alterar produção, não promover `curvature-back`, não reabrir
`arcs`/`curved-stroke` como se estivessem resolvidos e não fazer commit/push.

**Checkpoint anterior — invariância de representação (22/09):** a
conclusão anterior foi refutada por um gate mais forte. O mesmo contorno foi
reindexado por um ponto, um quarto, meia volta e o último ponto, e também
invertido, depois da suavização e antes da seleção de cortes. No alvo,
`curvature-back` dispara em `forward:{zero,one,quarter,last}`, não dispara em
`forward:half` e não dispara em nenhuma das cinco orientações invertidas.

A causa é concreta e anterior ao predicado de curvatura: `find_splice_points`
acumula giro linearmente desde o índice zero. No ponto intermediário do alvo,
o acumulado é 0,864188 rad no início canônico e gera corte; com meia volta é
0,712720 rad e o corte migra ao vértice seguinte, onde chega a 0,924820 rad.
Na inversão, a mudança de sinal coloca o corte do outro lado. A reparação exige
um trecho dirigido de três pontos terminando numa quina, portanto também deixa
de reconhecer a mesma vizinhança ao inverter a sequência. A fórmula isolada
de déficit de curvatura é invariável; a decisão integrada não é.

Em 66 casos, os disparos variam: somente `thin-neck-192-phase0.5` no canônico
e `forward:one`; ele mais `thin-neck-384-phase0` em `forward:quarter`;
`thin-neck-96-phase0` e `thin-neck-384-phase0` em `forward:half`; somente o
alvo em `forward:last`; nenhum caso nas orientações invertidas. O render muda
em 21/28/29/21 dos 54 controlados sob os quatro deslocamentos e em 47/54 nos
dois modos invertidos. As 12 imagens reais também não são invariantes: apenas
a Logo Perflex fica visualmente exata em `forward:one` e `forward:half`; nos
demais modos, mudam as 12. Parte substancial das diferenças do alvo fica fora
da ROI da junção. Todos os SVGs textuais mudam devido a `M`/ordem/direção, mas
o render confirma que não é apenas serialização.

O gate canônico reconstruído continua estável: **54/54 SVGs controlados** e
**12/12 reais** exatos aos relatórios anteriores, com somente as falhas antigas
`arcs-192-phase0` e `curved-stroke-384-phase0`. Sob representação alterada
surgem outras reprovações; elas são novas e não contam como solução das antigas.
Validação: **122 Python, 131 Rust e 2 doctests**, 66 saídas com flags desligadas
e **36 SVGs de produção** exatos.

**Decisão atual:** `curvature-back` **não está pronto para o próximo gate** e
continua experimental. Não adicionar threshold ou caso especial. Próximo
incremento técnico: investigar uma segmentação angular verdadeiramente
circular e uma descrição não dirigida da junção, preservando o caminho/fill;
somente depois reaplicar o predicado de curvatura e repetir deslocamentos,
inversões, 54 controlados e 12 reais. Detalhes e lista exata dos casos em
[experiments.md](experiments.md), seção “Invariância de representação do
`curvature-back`”. Produção intacta; sem commit/push.

Os comprimentos 6–10 ficam para uma rodada posterior com mais curvas pequenas
e casos reais. A referência de cor Delta E 8, quinas 45 e VTracer 0.6.15 continuam
mantidos. Uma futura avaliação da versão nova deve partir dos bloqueios já
medidos, sem repetir a consulta de existência da versão como se fosse novidade.

## Por que o comparador veio primeiro

O comparador cria uma referência repetível para avaliar mudanças futuras. Com
ele, poderemos melhorar uma imagem e verificar se vaca, Logo Perflex, cubo mágico
e Mickey sofreram regressões, sem depender somente da memória visual.

## Sequência depois do comparador

1. Reunir imagens próprias ou com licença livre para testes públicos.
2. Refinar a tolerância adaptativa de agrupamento das cores.
3. Detectar pequenas regiões e distinguir ruído de detalhes relevantes.
4. Avaliar o VTracer 1.0 em ambiente separado, sem substituir de imediato a
   versão `0.6.15` que já funciona.
5. Melhorar a geometria final: quinas, curvas, número de nós e frestas.
6. Consolidar o motor Python para execução no servidor e tratamento de erros;
   um comando de desenvolvimento `chromapath` é opcional, não requisito da 1.0.
7. Criar uma interface web simples, inicialmente com o motor Python existente.
8. Publicar a aplicação web; não criar instalador desktop.

## Direção da versão 1.0

A versão 1.0 será voltada a logos, ícones, mascotes e ilustrações vetorizáveis,
sem a promessa de tratar fotografias perfeitamente. A interface principal será
web, com envio da imagem, comparação visual e download do SVG. Decisão explícita
do usuário: somente web, sem versão `.exe`. Instalação e dependências serão
assuntos do servidor/ambiente de desenvolvimento, não do usuário do site.

## Decisões mantidas

- O programa não exigirá um número fixo de cores no fluxo principal.
- As escolhas técnicas deverão ser automáticas e baseadas na própria imagem.
- Machine learning só será considerado se as heurísticas tradicionais se
  mostrarem insuficientes.
- Gradientes e efeitos metálicos podem ser simplificados; eles não são a
  prioridade do MVP.
- O VTracer continuará como backend enquanto atender à qualidade necessária.
- Monetização e anúncios só serão avaliados depois de qualidade, experiência de
  uso e público real.

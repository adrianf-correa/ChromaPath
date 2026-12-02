# Integração controlada do oracle congelado

## Checkpoint atual: compilação nativa concluída; comparação ainda pendente

Retomada e610beb7cb8d4f0c8ba0f41ccd714f0c terminou exit 0; recibos/log
recebidos com tamanho/hash exatos. Libvips ELF, AOM 3.14.1 por função compilada
e participação no mapa de link verificados pelo launcher. SHA do archive AOM
é idêntico ao checkpoint anterior. Todas as 28 versões nativas do relatório
conferem exatamente com src/oracle/provenance.json do Windows frozen.

Bundle SHA a4100424a28b48a7c890526b1e08284b53ad1499664e5bd38a31983dc25b68e5.
Runtime anterior/snapshot 282 intactos; bundle NÃO ativado. Nenhum oracle
executado, candidata e serialização inalteradas. Não confundir compilação
ou dicionário igual com paridade científica A ou aprovação de produção.

Próximo, somente com autorização: runtime de teste separado usando o mesmo
Node/Sharp/addon/WASM/fitter, confirmar carregamento/versões reais e comparar
somente frozen-simple primeiro. Diferença real para antes de qualquer reparo.
LF/CRLF continua separado e sem mudança de serialização/hashes históricos.

## Histórico anterior

## Checkpoint atual: retomada controlada autorizada, sem ativação

Após revisar recuperação Meson e3955141dfeb4c1ab4bf0b9827296123, usuário
autorizou retomar desde Fontconfig. Launcher separado native_resume.py
verifica todos os recibos/draft/artefatos anteriores, usa marcador one-shot,
novos log/relatório e o Meson privado somente no PATH do processo.
Rust/flags/features permanecem os mesmos já revisados; nenhum teste científico
antigo é repetido. Native-build.log/report originais ficam preservados.

Só declarar bundle construído após conferir ELF, AOM compilada 3.14.1, mesmo
arquivo AOM da primeira build, participação no link e dicionário nativo frozen.
Runtime/candidata/SVGs/HTTP/fila não mudam, mesmo se a compilação terminar.
Ativação e oracle continuam fora do escopo; falha para sem retry automático.
Controlador Windows preparado e conferido; execução ainda exige senha local.

## Histórico anterior

## Checkpoint atual: bloqueio Meson diagnosticado; recuperação isolada

Recuperação e3955141dfeb4c1ab4bf0b9827296123 concluiu no Ubuntu: Meson
privado 1.11.0, Python 3.12.14, /usr/bin/meson 1.10.1 inalterado.
671 arquivos/6 links do target preservados, 712 fontes Fontconfig conferidas
com dois patches upstream, snapshot 282 intacto. Três recibos/draft/manifesto
recebidos hash-exatos e auditados. Draft exige autorização explícita e começa
em nova configuração Fontconfig; build ainda não retomada. Não ativar runtime
nem executar oracle. Isso resolve o requisito de ferramenta, não prova paridade.

### Preparação dessa recuperação (histórico)

A build privada c79798c3d1c44c1a925c9942fe481db3 compilou as primeiras
dependências e parou no Fontconfig: Meson 1.10.1 não atende >=1.11.0.
Não houve bundle libvips final/ativação/oracle. Log e relatório hash-verificados.
Usuário autorizou preparo de Meson privado e análise da retomada.

Wheel [Meson 1.11.0](https://pypi.org/project/meson/1.11.0/) fixado em lock
separado, py3-none-any/Python>=3.7, sem extras/transitives adicionais.
Ferramenta privada em venv sem pip/rede; /usr/bin/meson e venv original
preservados. Recuperação valida Fontconfig contra o archive e seus dois
patches upstream, registra hashes do target já compilado, mantém recipe-draft
original e gera outro draft BLOQUEADO que inicia no Fontconfig. Nova pasta
_build-meson-1.11.0 preserva configuração falhada. Etapas/features após
Harfbuzz permanecem literalmente iguais; FreeType/Harfbuzz second pass
continua sendo parte original obrigatória, não uma repetição do primeiro.

Aguardando execução/recibo do preparo da ferramenta privada. Nem recuperação
nem versões equivalentes de render são presumidas. Nada mudou em renderer
JS, candidata, métrica, pixels, API, concorrência, SVGs ou hashes históricos.

## Histórico anterior

## Checkpoint atual: preparo real concluído; build isolada autorizada

Preparo 7c63e23efc8644f2843760efd16e5d1e concluiu no Ubuntu; hashes dos
quatro relatórios recebidos, manifesto e lock foram conferidos no Windows.
282 arquivos protegidos intactos; nenhum pacote Cargo adicionado/atualizado.
Usuário autorizou somente build privada com Rust 1.92 instalado, sem os
dois flags nightly de diagnóstico já explicitados, limitando a um job.
Controlador guest_build.ps1 usa autenticação local e leituras de andamento;
não ativa biblioteca nem roda oracle. Ainda não há prova de AOM compilada
nem de equivalência científica. Runtime, candidata e SVGs continuam intactos.

## Histórico anterior

## Checkpoint atual: falha de transporte diagnosticada (14/10)

Inspeção read-only 85fa5b71b6b54dbf886afa156391c2a2 comprovou que o
ZIP e o checksum da tentativa aa72e749c4fe4ab7a9a1244528e65e0a chegaram
com 0 bytes. O pacote Windows permanece íntegro. Não houve extração/preparo,
compilação, alinhamento efetivo de AOM ou comparação oracle.

Correção restrita ao controlador: destinos ausentes verificados dentro
de pasta nova privada, cópia sem o NoReplace problemático do VirtualBox,
comparação tamanho/SHA256 de cada arquivo e sha256sum -c obrigatório.
Cópias antigas preservadas. Recepção de relatórios igualmente validada.
Essa alteração de transporte NÃO muda renderer, serialização ou ciência.
Próxima execução ainda precisa de autenticação local e recibo real.

Fonte primária para hipótese de causa: implementação
[GuestSessionTask::fileCopyToGuest](https://github.com/VirtualBox/virtualbox/blob/main/src/VBox/Main/src-client/GuestSessionImplTasks.cpp),
que abre CreateNew antes da consulta NoReplace e pode pular a escrita.
Não houve instrumentação do binário instalado; resultado vazio é fato
medido na VM, ligação com esse caminho de código é inferência.

## Histórico anterior

## Diagnóstico de transferência, sem mudança de runtime (14/10)

Guest Control autentica adrian UID 1000 e verificou 282 arquivos intactos.
A primeira transferência recusou --no-replace com um destino que era o
próprio diretório existente. Preparo do kit não chegou a rodar. Ajuste
restrito ao controlador Windows: cópia por arquivo com destino completo,
sem remover a proteção contra sobrescrita ou limpar a tentativa anterior.
Não é evidência nova de divergência do renderer ou da candidata. AOM
permanece a do runtime original; build/alinhamento/oracle continuam pendentes.

## Canal direto com VM confirmado, sem promoção do runtime (14/10)

Guest Control do VirtualBox executou /usr/bin/id na VM escolhida como
adrian UID 1000. Autenticação foi local/oculta e passada somente via stdin;
nenhum arquivo de senha ou mudança de configurações de rede/Guest Additions.
Não depende do controle gráfico de aplicativos e não instala SSH/WSL/Docker.

Novo controlador Windows guest_prepare.ps1 foi iniciado para transferir o
kit hash-fixado e executar SOMENTE o preparo offline em scratch privado.
Estado atual: aguarda senha local; nenhuma cópia/build/preparação nova
comprovada ainda. Relatórios serão recebidos no Windows automaticamente;
checagens de snapshot/identidade antecedem qualquer escrita na VM.

Sem alteração no core, renderer JS, candidata, qualidade, amostragem, API,
fila, concorrência, SVG/newlines ou locks de produção. AOM alinhada e
paridade ainda dependem das etapas reais subsequentes; acesso não é aprovação.

## Atualização: pré-requisitos confirmados, fontes fechadas (14/10)

Usuário executou cargo-cbuild 0.10.10 no Ubuntu com sucesso. Rust 1.92
side-by-side e helpers APT confirmados; não repetir preparação/toolchains/tests.
Novo kit native-alignment-20261014 fixa receita + todos os tarballs/patches
e os 350 crates pelos checksums do lock distribuído no librsvg congelado.
Somente VERSION_AOM muda para 3.14.1; dicionário completo restante preservado.

Execução manual atual é apenas prepare.sh; não compila ou ativa o renderer.
O Cargo.lock efetivo será podado offline/registrado no Ubuntu e comparado
como subconjunto do original, sem novos pacotes/versões. O grafo Windows
completo não foi recebido e não é presumido idêntico. Receita original
container é adaptada a paths privados/1 job/sem deleções; launcher condicional
registra flags de diagnóstico nightly omitidos sob Rust estável e exige
revisão explícita antes da build. Reprodutibilidade não é prova de pixels.

Roteiro: ubuntu-native-alignment.md. Runtime validado/AOM 3.15 fica intacto.
Build futura deve comprovar AOM pela função compilada/mapa de link, não só
metadata; ativação e observação frozen-simple continuam etapas separadas.
Nenhuma mudança de pipeline, renderer JS, candidata, MSE, amostragem,
EOL, HTTP, fila ou concorrência. Sem build/paridade Linux nova executada.

## Bloqueios Windows/Linux — preparação reversível (14/10/2026)

Contrato/protocolo/concorrência/renderer/candidata não mudaram. Não repetir
preparação/toolchains/tests Ubuntu. Roteiro manual em ubuntu-parity-blockers.md.
Bundle AOM 3.14.1 deve ser reconstruído isoladamente; Sharp 0.35.4 e demais
versões frozen continuam obrigatórias. Não substituir AOM pelo apt (estática),
editar versions.json/provenance, usar bundle antigo com outras libs ou mexer
no runtime que já funciona.

Fonte librsvg 2.62.91 revelou Rust >=1.92/cargo-cbuild >=0.10.10. Rust 1.90
do fitter permanece intacto. Preflight lista toolchains existentes sem instalar.
Se faltar compatível, execução depende de autorização para adicional isolada.
Inputs de build ainda precisam fechamento reprodutível; lock novo é só PLANO.
Não ativar suposto runtime alinhado ou declarar paridade antes da execução.

Novo observador EXPERIMENTAL externo ao snapshot, parity_compare.py: gates de
versões e hash do input, candidatos/wrappers; tap transparente dos bytes RGB
do pipe e hash dos pixels float64 integrados; comparação exata dos scores,
rankings, abstenções/controles e SVG. Fontes/pixels/decisões Windows não são
injetados no Linux; só hashes e relatórios de referência. Sem mudanças no
algoritmo, renderer, integração, política ou API. Parar no primeiro resultado
divergente; não tentar corrigir candidata. Execução Linux dessa sonda pendente.

EOL comprovado no legado simples: Windows 357 bytes/5 CRLF, Linux 352/0;
normalização em memória produz bytes/XML/geometria idênticos e render 1x/4x/8x
idêntico no MESMO engine frozen. Não prova equivalência de engines Linux/Windows.
Origem em write_text padrão de src/vectorize.py:39/:56, proposta newline='\\n'
NÃO aplicada. Regenerar baseline com LF alteraria 36/36 hashes históricos:
qualquer política determinística requer autorização e versionamento explícito.
Todos os 36 artefatos atuais foram lidos/verificados sem alterações.

## Evidência manual Ubuntu — primeiro check de runtime (06/10)

Capturas enviadas pelo usuário confirmam a execução da sonda no Ubuntu 26.04:
Python 3.12.14 isolado (sistema 3.14.4 preservado), Node 24.14.1,
Rust 1.90.0 e build do fitter concluída. O check validou executáveis ELF,
permissões e snapshot, mas encontrou AOM 3.15.0 no Linux contra 3.14.1
na referência Windows; renderer_exact=false. Nenhum fit/score/SVG do
oracle foi gerado nessa etapa; sua paridade permanece não executada.

Legado simples foi executado na VM e reprovou a igualdade estrita em bytes.
Comparação pelo SHA informado pelo usuário confirmou diferença exclusivamente
de EOL: Windows 357 bytes/5 CRLF versus Linux com conteúdo correspondente
a 352 bytes/LF. SHA da referência normalizada **apenas em memória** coincide
com o Linux (`b5a52e18af5eb7d1738791d31ded0b336c3ca2850990beb26a88aa623471a48c`).
Não houve edição de SVG, código, tolerância ou gate: equivalência de conteúdo
deste caso não é aprovação de byte-exact nem do runtime completo.

Resultados recebidos depois: Python selecionado **71 executados,
69 aprovados/2 skips**; fitter **1 aprovado**; visioncortex **131 aprovados
e 2 doctests aprovados**, sem falhas Rust. Não é a suíte completa Windows,
nem confirmação de contenção POSIX abrupta.

HTTP legado foi depois executado na VM: POST 202, queued → processing →
completed, segundo job queued, API/worker separados; SVG integral igual
ao pipeline direto Linux (SHA LF já diagnosticado), sem provedor e com
relatório de remoção de temporários. Comparação Windows permaneceu false e
production_approved=false. Não há aprovação byte-exact interplataforma.
Relatórios/manifesto e SVG brutos foram recebidos em TAR e inspecionados.
`outputs/backend-investigation/ubuntu-vm/received-audit.json` registra os
checks, evidências ausentes (binários/test logs) e o status C sem promoção.

Pacote Linux 1.3.3 oficial foi examinado sem execução, com integridade npm
verificada: AOM 3.15.0 integra estaticamente a libvips-cpp.so.8.18.6. Trocar
libaom do Ubuntu não troca essa dependência. Versões anteriores do bundle
mudam outros componentes frozen, portanto não são solução conservadora.
Receita identificada no gitHead `6e5971d333377743163edc3ad9e5d0b897abcbc9`
permite estudar rebuild com 3.14.1 sem trocar os demais números; exige
adaptação segura de paths/cleanup para VM sem container e confirmação de
recursos. Nada foi instalado/substituído/modificado para liberar a checagem.

Sharp é fixado em 0.35.4, com pacotes nativos específicos por plataforma.
A identidade completa continua sendo exigida. Não atualizar o manifesto
aprovado ou ignorar uma dependência para liberar o gate. Provas locais de
legado/HTTP/tests estão registradas acima; resolver o empacotamento do
renderer antes do oracle. Nenhuma mudança da candidata,
qualidade, pipeline legado, contrato HTTP, concorrência ou formato SVG.

## Continuação — validação na VM Ubuntu escolhida pelo usuário (06/10)

Ubuntu no VirtualBox é o alvo manual confirmado. Não instalar WSL2/Docker.
`docs/ubuntu-vm-validation.md` contém transferência, inventário, dependências,
build Rust nativo e gates. O snapshot ZIP inclui as fontes necessárias e
referências sem depender de .venv/node_modules/PE Windows ou clone incompleto.

`tools/ubuntu_vm/runtime.py` registra hashes do runtime ELF em diretório
separado e verifica a integridade do snapshot. Esta é sonda explícita, não
mudança da proveniência aprovada nem configuração default de produção.
O fitter ELF mantém o filename esperado pelo core, sem alterar esse core.
WASM, versão Node/Sharp, métricas, sampling e gates permanecem congelados.
Diferenças no dicionário de bibliotecas do renderer bloqueiam a rodada;
não são apagadas ou reinterpretadas automaticamente.

Worker VM reutiliza `api/job_worker.py` via launcher experimental, mantendo
fila, fencing, timeout e concorrência. Auditoria HTTP reutiliza a prova
existente, alterando somente o módulo de lançamento desse worker. Core
e HTTP usam referências correspondentes às suas etapas; não duplicar
preprocess nem considerar igualdade de winner suficiente para paridade.

O inventário/setup/build/tests precisam ser executados pelo usuário dentro
da VM. Nenhuma execução Ubuntu ou aprovação Linux foi declarada nesta sessão.
Nenhum deploy pago, commit/push ou alteração em src/contratos de jobs.

## Checkpoint atual — preparação Linux / Render Flex (06/10/2026)

**Decisão C: o pacote runtime Windows ainda não é compatível/homologado em
Linux.** Este host não possui Docker/VM nem WSL instalado. Não houve execução
Linux, registro de Workflow ou deploy pago. A aprovação local abaixo permanece
válida; não é evidência de paridade Linux.

Nesta rodada foram preparados receita Docker não-root/base por digest/lock
Python com hashes, harness de validação legado fail-closed, referências
Windows reutilizadas e plano de piloto. Resolução de wheels Linux é diferente
de instalação/execução Linux. Node/fitter atuais são PE/Windows e a proveniência
exige hashes exatos; não houve bypass, mudança de renderer nem de candidata.

Revisão do SDK Render 1.2.0 real, **offline**, encontrou e corrigiu a ausência
do obrigatório `Retry.wait_duration_ms`; retries continuam zero. Adapter
usa chave idempotente de tentativa e consulta de status. Dependência opcional
fixada. Corrigido também o nome inválido `fuvicorn` para a versão já usada
`uvicorn==0.53.0`. Nenhuma versão científica foi trocada.

`tools/pilot_serial_dispatch.py` é modelo experimental de reserva/run_id/
reconciliação: permanece reservado enquanto o executor não confirmar término;
dispatch ambíguo não dispara outro job. Testes locais cobrem fila de três,
falha, timeout, restart e duplicação. NÃO é um dispatcher cloud implantado.
`deploy/render_workflow.py` exige autorização explícita e factory validada,
ainda inexistente para armazenamento remoto; não inicia por padrão.

**301 testes Python passaram, zero skips/falhas.** Suite Rust anterior
131 + 2 doctests + 1 fitter reutilizada; nenhuma fonte Rust mudou.
Preservação científica/HTTP/fila e hashes dos 36 SVGs novamente conferidos,
sem nova regeneração/gate. SDK e dispatcher validados offline não certificam
contenção POSIX, Linux pesado ou disponibilidade cloud.

Armazenamento recomendado para o piloto: Postgres privado de estado/ledger
e blobs temporários, mantendo publicação transacional e as interfaces
JobStore/ArtifactStore. Conectores e composição remota ainda faltam.
SQLite/disco local não são compartilhados entre API e tarefas on-demand.

Plano completo, comandos realmente disponíveis, matriz de paridade,
segurança, polling, custo estimado e checklist de 12 passos:
[private-pilot-deploy.md](private-pilot-deploy.md).
Evidências: `outputs/backend-investigation/linux-pilot-preflight/`.
Nenhuma alteração em `src/`, API legada, contratos de jobs, qualidade,
supersampling, SVG, concorrência 1 ou timeout 600 s; sem commit/push.

## Checkpoint atual — Web assíncrona PRIVADA experimental (05/10/2026)

**Decisão operacional: fila e um job pesado de cada vez.** O fluxo experimental
está implementado separadamente da API existente. `api/app.py` e
`POST /vectorize` continuam intactos; nenhum oracle foi exposto publicamente.
Não houve mudança da candidata, qualidade, supersampling, perturbações,
fitter ou parâmetros de seleção. Não houve novo estudo de performance.

### Fronteiras e fluxo

`Upload → entrada temporária → INSERT queued → HTTP 202/job_id →
worker separado → processing → resultado integral → completed → download`.
Erros levam a `failed`, nunca a SVG parcial.

| Camada | Implementação experimental | Responsabilidade |
| --- | --- | --- |
| HTTP privado | `api/jobs_app.py` | Upload validado, status e download; não vetoriza |
| Domínio | `api/job_domain.py` | Estados, interfaces JobStore/ArtifactStore/Executor e lifecycle |
| Fila/metadata local | `SQLiteJobStore` | FIFO persistente, claim transacional, um processing global |
| Arquivos locais | `LocalArtifacts` | Namespace aleatório privado, input e publicação atômica |
| Supervisor separado | `api/job_worker.py` | Lock vitalício exclusivo, processo descartável, timeout/falhas |
| Conversor | `api/job_convert.py` | Reutiliza preprocess_and_vectorize, sem copiar o oracle |
| Provedor opcional | `api/render_executor.py` | Dispatch/task SDK isolados, com dependências injetadas |

O HTTP não inicia subprocessos de conversão, BackgroundTasks pesadas nem
um pool oculto. Múltiplos processos HTTP podem usar a mesma fila local.
Um claim `BEGIN IMMEDIATE` impede dois processing simultâneos, inclusive
sob disputa. Há também lock de supervisor, impedindo dois workers locais
de iniciar. O worker processa uma tarefa e só então busca a próxima.
Inicialmente **todos** os jobs dessa fila são serializados, não só oracle.

### Contratos HTTP / frontend, sem redesign

Todas as chamadas reais exigem `Authorization: Bearer <token privado>`.
O token nunca é enviado ao worker como argumento Render, incorporado ao
SVG nem retornado ao cliente. Não embutir segredo em um bundle público.
Este experimento é de um operador privado, não uma implementação de
autenticação/ownership multiusuário.

| Endpoint | Entrada / resposta | Erros principais |
| --- | --- | --- |
| `POST /jobs` | multipart `file`; `202`, `Location` e JSON com `job_id` | 400 inválida, 413 excessiva, 503 fila cheia/indisponível |
| `GET /jobs/{id}` | `200`, estado e timestamps, sem SVG no polling | 404 inexistente/expirado |
| `GET /jobs/{id}/result` | `200 image/svg+xml`, download attachment | 409 não completed; 410 arquivo perdido; 404 expirado |

JSON de status:

```json
{
  "job_id": "<UUID hex>",
  "status": "queued",
  "created_at": 0,
  "started_at": null,
  "finished_at": null,
  "expires_at": 3600,
  "progress": null,
  "error": null,
  "status_url": "/jobs/<id>",
  "result_url": null
}
```

Timestamps acima ilustrativos, em segundos Unix. `result_url` aparece apenas
em completed. Em failed, `error` contém código estável (`conversion_failed`,
`timeout`, `worker_lost`, `oracle_disabled`) e mensagem genérica, não stack,
paths ou segredos. `Retry-After: 2` orienta polling; `Cache-Control: no-store`
evita status/resultados obsoletos. CORS permite apenas os dois origins
localhost já usados no protótipo; preflight permitido não autoriza POST/GET.

O frontend precisa somente: enviar FormData sem definir manualmente seu
Content-Type, guardar job_id, mostrar “na fila”/“processando”, consultar status
a cada ~2 s e baixar o SVG quando completed; mostrar erro claro se failed.
Parar polling em terminal/404 e interromper a consulta ao sair da tela.
Não há porcentagem nem posição estimada inventada. O cliente pode manter
a referência local para comparação. Nenhum redesign/código frontend criado.

### Política explícita de armazenamento e limites operacionais

Valores iniciais **do experimento**, não limites geométricos/da candidata:
16 MiB por arquivo; 16 jobs pendentes; upload/fila em espera expiram em 1 hora;
resultado/metadata terminal expiram 1 hora após término. Timeout de conversão
**600 s**, incluindo startup do processo; comporta jobs de minutos sem conexão
HTTP aberta. O corpo multipart total admite 64 KiB extras para overhead;
limite é verificado também durante recebimento, antes da interpretação.
Settings permite configuração de infraestrutura; o cliente não escolhe perfil,
timeout, parâmetros de qualidade ou candidatos.

Claim renova a janela de expiração da entrada a partir do início do
processamento, pelo menos até o deadline; um job que aguardou quase 1 h
não expira no meio de uma conversão válida. Input some imediatamente ao
término; uma tentativa abandonada perde os arquivos ao expirar mesmo sem
worker ativo. Sua pequena reserva/fence no banco permanece até confirmação
de término, impedindo outra conversão concorrente; ela não habilita download.

Upload é fechado mesmo em erro; formato real deve coincidir com extensão,
conteúdo precisa ser válido e não animado. Arquivos não são acessíveis por
rota estática. IDs não vêm do filename; namespace usa UUID e valida containment.
Entrada é publicada antes do queued para que o worker nunca leia upload parcial.
PNG/JPEG/WEBP mantêm o pipeline original, EXIF e preprocessamento existentes.

O worker copia input para scratch privado e direciona TEMP/TMP/TMPDIR do filho
para esse scratch. Assim os temporários existentes de preprocessamento,
backend/renderer/fitter ficam sob a tentativa, sem alterar sua geometria.
No sucesso, o token/status/deadline são conferidos sob transação; somente
então SVG completo e XML válido são copiados para `result.tmp`,
fsync/rename e completed. Entrega duplicada/antiga não inicia conversão,
sobrescreve resultado ou apaga os arquivos de um job já concluído.
Antes disso GET result recusa acesso, mesmo se o arquivo interno já existir.

Input é removido imediatamente no término; falha elimina qualquer resultado.
Scratch desaparece após sucesso/falha/timeout normal. Sweep HTTP a cada 60 s
e entre jobs limpa expirados, metadata e uploads órfãos; scratch abandonado
é removido apenas sem tentativa ativa. Nunca remover a raiz configurada ou
uma pasta alheia. A lógica de expiração impede download mesmo antes do sweep.
Com todos os serviços desligados a exclusão física espera sua retomada:
**TTL não é garantia de exclusão enquanto offline**. Deploy remoto precisará
também lifecycle/cleanup independente e reconciliador de falhas.

### Falhas, fencing e recuperação

Sem retry automático de conversão. O cliente pode enviar novo job após failed.
Um token interno por tentativa impede publicação atrasada ou duplicada.
Fim depois do deadline é failed, não completed. GET pode reportar timeout
sem liberar a vaga processing: liberar antes de confirmar término do processo
permitiria dois jobs pesados em paralelo.

Windows reutiliza a contenção Job Object já testada, com kill-on-close, sem
introduzir cap de RAM de 512 MiB. O conversor aguarda `go` até ser anexado,
antes de importar/executar o pipeline e iniciar descendentes. Timeout encerra
**toda a árvore possuída**, não somente o Python externo. Reiniciar o supervisor
sob lock exclusivo invalida processing anterior como worker_lost; sem retry.

POSIX usa process group para timeout normal. **Queda abrupta/SIGKILL do
supervisor não está homologada como equivalente ao Windows Job**: se houver
tentativa anterior, o worker POSIX recusa recuperação automática, em vez de
iniciar outro fit potencialmente concorrente. Antes de deploy Linux, exigir
contenção pelo container/supervisor, comprovar término da árvore anterior e
validar a recuperação. Não mascarar esse limite como deploy pronto.

### Render Workflows Flex — alvo avaliado, não implantado

Documentação oficial consultada: [Workflows](https://render.com/docs/workflows),
[definição de tarefas](https://render.com/docs/workflows-defining),
[SDK Python](https://render.com/docs/workflows-sdk-python).
Flex fornece até 1 CPU/4 GB RAM e tarefas isoladas on-demand; não assumir
512 MiB seguros nem usar ~123 s locais como SLA de Flex. O orçamento medido
de ~459 MiB por conversão não inclui necessariamente todo o coordenador/HTTP.
Cabe avaliar Flex primeiro em pilot privado, respeitando recursos reais.

`RenderExecutor.submit` recebe um ticket **já reservado exclusivamente** e
chama `start_task`, não `run_task` (que aguardaria término). Payload tem só
job_id e token de tentativa; nunca raster/SVG, credenciais globais ou paths
locais. `workflow_app` define task Flex, timeout 600 s e retry zero, injetando
a função de execução. SDK/import são opcionais; o domínio não importa Render.
`api/requirements-workflows.txt` separa a dependência opcional.

**O controle de um job é do ChromaPath, não dos limites agregados do provedor.**
Para cloud, dispatcher serial deve persistir o run_id, reconciliar falhas/
dispatch ambíguo e só liberar a vaga depois de confirmação de término.
O task valida a tentativa no store compartilhado, publica via ArtifactStore
e devolve apenas metadata. Não despachar cada upload sem essa reserva.

Não houve SDK real instalado/testado, task remoto, gasto ou configuração
de conta. O adaptador foi testado com cliente/decorador simulados. A dupla
SQLite/filesystem funciona **apenas em host compartilhado local**; instâncias
Render independentes não compartilham seus diretórios. Para integração real:
JobStore transacional compartilhado (por exemplo Postgres), ArtifactStore
temporário remoto, dispatcher/reconciliador/lifecycle, TLS/auth privados e
runtime Linux numericamente equivalente. Não enviar binários Windows ao Flex.
Esses conectores/deploy não são apresentados como já implementados.

### Inicialização local privada

Defina nos dois terminais o mesmo token privado longo e a mesma raiz dedicada.
Não usar diretório de corpus/outputs de investigação como raiz de jobs.

```powershell
$env:CHROMAPATH_JOBS_ROOT = "$env:TEMP\chromapath-private-jobs"
$env:CHROMAPATH_JOBS_TOKEN = "<segredo privado com pelo menos 24 caracteres>"
$env:CHROMAPATH_JOBS_PROFILE = "legacy"
python -m uvicorn api.jobs_app:configured_app --factory --host 127.0.0.1 --port 8001
```

Segundo terminal, mesmas variáveis:

```powershell
python -m api.job_worker
```

Somente para teste privado explicitamente autorizado: perfil servidor
`frozen-oracle` e worker `--allow-oracle`, com runtime congelado verificado.
Ele reutiliza band-pipe/128/cache-off já validado; não altera src/oracle nem
o transporte padrão da CLI. Sem esse opt-in o worker falha oracle_disabled.
A API pública anterior continua iniciada por `api.app:app`, sem essas rotas.

### Validação e recomendação

32 testes novos cobrem contratos HTTP, fila cheia, atomicidade/concorrência,
expiração, órfãos, tentativa atrasada, proteção de paths, falha/timeout,
publicação e isolamento Render, scratch de todos os intermediários,
encerramento de descendentes no Windows, duplicação/fencing e expiração
sem liberar capacidade de uma tentativa não confirmada.
Prova real reproduzível: `python -m tools.async_job_audit <imagem>`;
acrescentar `--profile frozen-oracle` somente para teste privado.
Evidências em `outputs/backend-investigation/async-jobs/`.

Os dois fluxos HTTP reais usaram processos distintos, retornaram 202,
percorreram queued/processing/completed, mantiveram o segundo job na fila
e reproduziram byte a byte o SVG do pipeline existente em cada perfil.
Sem reabrir benchmarks/gate científico; uploads/resultados do teste removidos.
A suíte Python final, preservação de fontes/corpus/36 SVGs e limites do SDK
estão registrados em `test-results.json` e `integration-decision.json`.

**Resultado final: 288 testes Python aprovados, zero skips/falhas** (32 novos).
131 Rust + 2 doctests + 1 fitter aprovados no checkpoint anterior e reutilizados:
nenhuma fonte científica/Rust foi alterada. Hashes atuais confirmam candidata,
API legada, corpus e 36 SVGs preservados; a regeneração anterior continua válida,
sem reexecutar gate/benchmarks de um pipeline inalterado.

**Recomendação:** manter privado e um worker; validar runtime Linux +
armazenamento/dispatcher compartilhados, então fazer pilot Flex sem publicar
oracle. Alternativa simples enquanto isso é worker dedicado com ~2 GiB de
orçamento de execução e contenção comprovada, acrescentando OS/API; não é
mínimo de VM garantido. Não criar frontend público ou escalar jobs antes desses
gates operacionais. Sem commit/push.

## Checkpoint anterior — execução por faixas e orçamento Web (05/10/2026)

**Candidata científica congelada; decisão operacional B.** O perfil aprovado
continua opt-in, transporte padrão `full-pipe`, perfil legado padrão e API
sem ativação. A alternativa exata `band-pipe` foi validada experimentalmente,
mas não promovida nem exposta por parâmetro público nesta rodada.

### Separação entre algoritmo e infraestrutura

`core.py`, backend, elegibilidade, candidatos, fitter, composição,
27 condições, MSE, comparação pareada e fallback permanecem inalterados.
`transport.Session` aceita internamente `strip_native_rows` e
`renderer_cache`. A sonda `tools/oracle_web_budget/` reutiliza a implementação
de produção, sobrescrevendo somente a sessão: `band-pipe`, 128 linhas nativas,
cache Sharp desligado. Produção não importa a sonda nem seus resultados.

O worker mantém o pipeline Sharp do SVG completo, usa extrações consecutivas
`clone().extract(...)` e envia um cabeçalho, bytes RGB ordenados por faixa
e footer final. Há backpressure e hash incremental quando solicitado.
Python usa o mesmo integrador exato por faixas/halo e a mesma MSE float64.
Não há novo viewport, filtro, rasterizador ou recorte do SVG. Nenhuma
observação é descartada; não há early-exit de seleção.

O buffer RGB de saída completo deixa de ser materializado em entradas
grandes; isso **não garante memória constante de Sharp/Cairo**. No Cubo:
raw completo 288,28 MiB → buffer máximo de faixa 29,41 MiB, mantendo array
nativo de 35,99 MiB. Mais extrações custam CPU: nos cinco casos,
351 observações exigem 1.809 avaliações por faixa, contra 351 em full.
Continuam dez inicializações Node (backend + renderer por imagem) e nenhum
raw temporário em disco.

A string de telemetria `execution.transport` ainda descreve o caminho
default full-pipe/integrador. Para identificar o transporte efetivo da sonda,
usar `measurement.mode`, `native_stripe_rows` e os registros do worker;
essa string histórica não comprova que a sonda executou full.

### Falha fatal de transporte

Após um cabeçalho enviado, uma falha de extração não pode produzir uma
decisão parcial nem deixar Python esperando bytes indefinidamente.
O handler fecha stdin e executa `process.exit(1)`; o consumidor recebe
EOF/erro explícito. Não existe fallback silencioso para `normal` em erro
de infraestrutura. O harness tem watchdog/Job para terminar somente seus
processos em bloqueio; não é timeout nem regra do produto.

O incidente anterior sob 512 MiB e sua intervenção manual foram preservados.
O mesmo caso agora termina com erro em ~1,050 s, sem watchdog/SVG parcial.
O teste fatal sintético e uma conversão saudável inteira (54 renders)
confirmam os dois caminhos após a correção. O certificado compara o worker
inteiro com a versão da equivalência fresca: somente o ramo fatal mudou.

### Evidência e custo operacional

`outputs/backend-investigation/oracle-web-budget/decision.json`:
86 inputs (20+66), 80 aplicáveis/seis N/A, 5.373 renders frescos, igualdade
exata de raw, integração/bits, scores, decisões e SVGs. Esses resultados são
reutilizados após o certificado do ramo fatal, não alegados como reexecutados.
256 Python sem skips; 131 Rust + 2 doctests + 1 fitter já aprovados/reutilizados
com fontes inalteradas; 36 SVGs legados regenerados/exatos e hashes conferidos.

Comparação atual na mesma amostra: full → faixas, média 20,338 → 27,944 s,
pior 89,523 → 123,477 s, pico simultâneo RSS 925,80 → 459,05 MiB.
CPU/tempo aumentam; não assumir melhoria simultânea de velocidade e RAM.
Medições frias locais de conversão preparada, não SLA HTTP.

Windows Job limita commit agregado do motor após imports: 512 MiB falha
6/6, 1/2/4 GiB concluem 6/6. RSS amostrado não é commit autoritativo e
nenhum desses testes equivale a cgroup Linux ou orçamento total de servidor.
Fila experimental de 1/2/3 processos frios inclui coordenador nos picos.
Dois Cubos concorrentes: ~199 s por imagem, RSS agregado ~925,73 MiB,
commit observado ~2125,69 MiB. Mais workers não dão aceleração proporcional.

**B:** fila assíncrona e workers limitados são necessários para a próxima
discussão Web; não foram implementados. Planejamento inicial para validação:
2 GiB de execução/um worker/dois núcleos distintos, ou 4 GiB para discutir dois,
acrescentando OS/API e validando plataforma/quota reais. Não é mínimo garantido.
Linux ainda depende de empacotamento e equivalência do fitter.
Sem nova API, limites públicos, alterações científicas ou commit/push.

## Checkpoint anterior — performance exata (05/10/2026)

O algoritmo está congelado; sua execução foi otimizada com paridade
fresca nos 20+66 (5.373 renders). Continua opt-in e não ativado na API.
Uma sessão Node por avaliação, além do backend WASI separado; um lote em
ordem, transporte SVG por bytes e RGB por stdout com backpressure.
Todos os candidatos distintos e as 27 condições são processados.

`src/oracle/transport.py` e `worker.cjs` implementam esse transporte.
O `render.cjs` antigo permanece como referência independente, não é o
renderer iniciado por frame no caminho otimizado. A integração em 64
linhas nativas com halo conserva o canvas/footprint completo; somas de
bytes são feitas por adições float64 exatas, sem redução de precisão.
Os bytes RGB são uint8 como antes. `core.py` e as funções de backend,
elegibilidade, fit e composição não foram alterados.

Nenhum cache raw é habilitado: no protocolo canônico as chaves completas
são distintas. A sessão pode testar cache exato em pedidos repetidos,
mas não presume que duas fases dão o mesmo pixel. Não guarda todas as
rasterizações ou todos os arrays nativos para decidir.

**Decisão B:** média 66,559 → 21,489 s, pior 248,575 → 94,160 s.
Pico simultâneo observado **484,67 → 924,04 MiB**, um trade-off de
implementação. Node mantém um raw completo/caches internos; Python
mantém faixas/halo/native e libera cada frame após MSE. O Cubo 8× raw
tem ~288 MiB. Antes havia 14,275 GB de escrita raw por imagem grande;
agora não há arquivo raw/SVG de amostragem temporário. Arquivos de
backend e diagnósticos menores são preservados.

Não há garantia de memória constante do renderer, portabilidade já
comprovada para Linux ou latência de web síncrona. Não somar máximos
separados para estimar RSS: a auditoria coleta árvore de processos no
mesmo instante. Evidências:
`outputs/backend-investigation/oracle-exact-performance/`.
Detalhes e benchmark completo em [experiments.md](experiments.md).

As seções abaixo descrevem o contrato científico e o histórico da
integração. Referências aos renders por arquivo/bandas do gate são a
origem do protocolo, não a infraestrutura ativa do perfil otimizado.

## Dois perfis, nenhuma ativação silenciosa

O perfil legado continua padrão: Python/VTracer 0.6.15 e os parâmetros
existentes. `use_oracle=True`, ou `main.py --frozen-oracle`, habilita
explicitamente o perfil que foi aprovado no gate e na revisão humana dos
cinco trade-offs. A API web existente não foi alterada nem ativada implicitamente.

Essa separação é importante: a candidata do gate não era apenas uma escolha
RGB aplicada ao SVG do VTracer stock. Sua base já incluía o backend WASI
congelado, `local-guard-contact-tip`, `hole-run-relative`, `curve_anchor`,
`curvature-back` e a representação `forward:zero`. São os mesmos pré-requisitos
aprovados, sem uma nova promoção individual ou alteração geométrica.

O perfil controlado reproduz essa base inteira. Portanto, seus SVGs podem
diferir do legado inclusive quando o vencedor é `normal`. A comparação correta
para a intervenção do oracle é **base aprovada → variante**, não
**VTracer stock → variante**. Ambos os deltas estão separados na auditoria.

## Responsabilidades

- `src/vectorize.py`: entrada pública; carrega o oracle apenas quando solicitado.
- `src/preprocess.py`: preserva o pré-processamento e propaga a opção explícita.
- `src/oracle/core.py`: funções numéricas transplantadas sem alteração de AST.
- `src/oracle/pipeline.py`: transporte, composição, elegibilidade e decisão.
- `src/oracle/backend.cjs`: WASI com diretório temporário privado por conversão.
- `src/oracle/render.cjs`: cópia byte-exata do renderer aprovado do gate.
- `src/oracle/provenance.json`: identidade da candidata, funções, engine e binários.
- `tools/oracle_production_probe.py`: instrumentação futura usa a implementação
  de produção, não uma cópia paralela da lógica.
- Sondas históricas: referências congeladas, intencionalmente não reescritas.

Produção não importa `tools/`, não consulta um corpus, não carrega fits/decisões
salvos e não depende do diretório corrente do chamador.

## Contrato congelado

1. Segmentação/contornos com o WASM aprovado e os flags exatos acima.
2. Único subtrecho pré-declarado: maior comprimento físico entre trechos com
   3–100 vértices geométricos e pelo menos três pontos `peaks_contact`.
   Empates por índice de contorno/segmento, sem retry por qualidade do fit.
3. `normal`, `start`, `end`, `both`: os mesmos ajustes nativos/originais,
   parâmetros congelados e `retract_handles` existentes. A ordem/fill/transforms
   do SVG composto são preservados. Somente um comando cúbico pode mudar.
4. Aliases apenas com controles e SVG completo exatamente iguais.
5. 27 realizações: fatores 2/4/8, oito fases e controle de origem/padding.
6. Mesmo supersampling, RGB sobre branco e integração exata por área para a
   grade nativa. MSE RGB float64 com a mesma ordem de somatórios em blocos.
7. Um representante precisa vencer estritamente todos os outros em todas as
   realizações pareadas. Caso contrário, `normal`. Nenhum epsilon, score
   combinado, threshold de margem, veto ou política por fixture.

Uma entrada sem trecho elegível, ou com fit recursivo incompatível com o
protocolo de uma cúbica, é não aplicável: o wrapper conserva o fluxo legado.
Isso não é uma abstenção pontuada nem uma aprovação artificial.
Falha de runtime/renderer interrompe com erro explícito; não escolhe uma
variante usando apenas parte das 27 realizações.

### Limitações aprovadas, não corrigidas nesta integração

A referência MSE usa `convert("RGB")`, descartando alpha, enquanto o renderer
achata sobre branco. Essa política conhecida foi preservada literalmente.
A candidata intervém em apenas um trecho por imagem, não otimiza todos os
paths. As falhas independentes antigas e os trade-offs aceitos permanecem.

## Runtime local e servidor

No checkpoint local, preparar sem recompilar/tunar:

```powershell
python -m tools.prepare_oracle_integration
python main.py "samples/minha-imagem.png" --frozen-oracle -o "outputs/aprovado.svg"
```

A preparação verifica os hashes aprovados e copia WASM, fitter e dependências
Sharp para `runtime/frozen-oracle/` (ignorado pelo Git). Os artefatos históricos
em `outputs/` são somente a fonte local de instalação, não uma consulta de
produção. O programa usa exclusivamente o runtime implantado.

Configuração de implantação: `CHROMAPATH_ORACLE_RUNTIME` e
`CHROMAPATH_ORACLE_NODE`. O Node e os engines devem coincidir com a identidade
congelada; uma atualização silenciosa é rejeitada. O `NODE_PATH` da conversão
é isolado, e flags de investigação herdados do ambiente são removidos.

O fitter atual é um binário interno Windows x64 do servidor/desenvolvimento.
Não é instalador nem versão desktop para o usuário final. Um servidor Linux
exigirá empacotamento/build equivalente e validação de identidade numérica;
esta rodada não demonstra portabilidade nem disponibiliza uma distribuição
autossuficiente a partir de um clone sem os artefatos locais.

Não modificar os manifests históricos para acomodar alterações autorizadas
em `src/`. A auditoria nova guarda o snapshot anterior, exige todos os
componentes científicos originais intactos e distingue explicitamente os
dois adaptadores de produção autorizados.

## Verificação e custo

Evidências desta integração:
`outputs/backend-investigation/oracle-production-integration/`.

- `parity.json`: novos backend, elegibilidade e fits de produção nos 20+66.
- `fresh-raster.json`: todas as 27 realizações novas em quatro controles.
- `performance.json`: conversões completas novas, sem replay, incluindo Cubo.
- `entrypoint.json`: fluxo público real incluindo pré-processamento.
- `integration-decision.json`: decisão final, autorização humana, limites
  de ativação e hashes do código integrado.
- `scope-preservation.json`: nenhuma alteração fora do comando elegível em
  relação à base aprovada.
- `production36.json`: regeneração, não mera leitura, dos 36 SVGs legados.
- `test-results.json`: Python, Rust, doctests e observador/fitter.

A paridade completa reutiliza observações raster históricas somente após
igualdade exata do SVG produzido e do wrapper/fator/fase/origem; arrays nativos
do gate também têm SHA verificado. Não fornece fits, scores ou decisões à
produção. Scores, rankings e comparação pareada são recalculados pelo núcleo
compartilhado. Renders novos separados exercitam o transporte real.

Tempo/memória são descritivos na amostra registrada, não SLA global.
Pico do processo Python e pico amostrado do Node são reportados separadamente;
não equivalem ao pico agregado simultâneo de toda a árvore de processos.
Buffers temporários raw ocupam disco e caches internos ainda podem ocupar RAM.
Não foi introduzida otimização ou política mais barata.

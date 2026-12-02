# Piloto privado Linux / Render Flex

Checkpoint: **06/10/2026 — decisão C, ainda não pronto para subir**.
Nenhum recurso Render foi criado, nenhum deploy pago foi autorizado ou feito.
A qualidade congelada e o protótipo HTTP local continuam aprovados.

**Continuação:** o usuário confirmou Ubuntu existente no VirtualBox.
A validação agora seguirá [ubuntu-vm-validation.md](ubuntu-vm-validation.md),
sem instalar WSL2/Docker. O pacote manual está preparado; primeiro obter
inventário dentro da VM. A receita Docker abaixo fica como preparação anterior,
não como instrução a executar nesta rodada.

## Evidência e limites desta rodada

O host é Windows. Na checagem anterior não foi encontrado executor Linux
acessível pelas ferramentas; o usuário depois confirmou a VM VirtualBox.
O comando WSL existe, mas o subsistema não está instalado. Não houve execução Linux. Instalar
virtualização, alterar recursos do Windows ou reiniciar requer autorização.

O pacote atual do oracle contém Node e fitter PE/Windows. A verificação de
proveniência exige seus hashes exatos; o render também confere as versões de
Sharp e bibliotecas. Copiar o pacote para Linux, renomear o executável ou
desligar essa verificação **não** constitui portabilidade/paridade.

| Item | Evidência atual | Falta antes do piloto |
| --- | --- | --- |
| Python Linux | Resolução de 18 wheels CPython 3.12; lock com hashes | Instalação e execução num Linux real |
| Legado | Referência pequena preparada no Windows | HTTP/worker Linux e SVG idêntico |
| Oracle simples/médio/pesado | Referências Windows existentes reutilizadas | Runtime Linux autenticado e comparação de decisões/SVG |
| Falha, timeout e cleanup | Testes locais de processo e armazenamento | Exercício POSIX real, inclusive queda abrupta |
| Dispatcher | Modelo persistente e testes com executor simulado | Store compartilhado e execução/reconciliação cloud |
| SDK Render | SDK 1.2.0 real validado offline, rede proibida | Registro e tarefas reais após autorização |

Não foi repetido o gate 54+12 nem recalculado score do oracle.
Evidências em `outputs/backend-investigation/linux-pilot-preflight/`:
inventário, resolução de wheels, base Docker, SDK offline, logs e referências.

## 1. Receita de validação Linux — não é uma imagem de deploy do oracle

`deploy/linux-validation.Dockerfile` fixa a imagem oficial
Python 3.12/bookworm linux/amd64 por digest e instala
`deploy/requirements-linux.lock` com `--require-hashes`.
Executa como UID/GID 10001, sem copiar corpus, outputs, segredos, Node Windows
ou binários do oracle. Corrigido somente `fuvicorn` → `uvicorn==0.53.0`;
as versões das dependências existentes foram preservadas.

Depois de disponibilizar um Docker Linux, a partir da raiz do repositório:

```sh
docker build --platform linux/amd64 -f deploy/linux-validation.Dockerfile -t chromapath-linux-validation .
mkdir -p linux-validation-results
chmod 777 linux-validation-results
docker run --rm --network none --init \
  --mount type=bind,src="$(pwd)/linux-validation-results",dst=/validation \
  --mount type=bind,src="$(pwd)/outputs/backend-investigation/linux-pilot-preflight/references",dst=/references,readonly \
  chromapath-linux-validation \
  python -m tools.linux_pilot_preflight --output /validation --reference /references
```

O diretório de resultados acima deve ser **novo e dedicado**: o chmod permite
ao usuário do container gravar apenas esses artefatos locais. Não aplicar
permissões amplas ao repositório, uploads privados ou segredos.
No Windows, usar mounts absolutos adequados ao Docker Desktop, depois de
instalado/autorizado. A etapa build usa rede; a validação não precisa de rede.

O código de saída **2 é deliberado**, mesmo se o legado passar: esta receita
não contém o runtime Linux homologado do oracle. Conferir `linux-result.json`,
logs, parity, cleanup e skips; não tratar saída parcial como aprovação.
A imagem copia somente os testes de jobs/coordenação, não a suíte científica.
Testes exclusivamente Windows não comprovam contenção POSIX.

Para liberar o oracle será necessário preparar um pacote Linux a partir das
fontes/locks exatos aprovados: Rust/fitter nativo, WASM existente, Node e Sharp
Linux. Auditar permissões executáveis, loaders e versões nativas. Os sources
Rust hoje referenciam artefatos experimentais locais; exportar esse conjunto
completo sem depender de caminhos Windows. Não usar
`prepare_oracle_integration.py` como se já fosse um build Linux.
Uma autorização posterior de portabilidade deverá definir proveniência
Linux e demonstrar paridade antes de mudar o verificador de runtime.
Esta rodada não altera `src/`, Rust nem hashes aprovados.

## 2. Matriz de paridade e falhas

`tools/prepare_linux_pilot_references.py` criou um caso legado pequeno e
copiou três referências existentes, sem novos fits:

| Caso | Origem | Comparação obrigatória |
| --- | --- | --- |
| legacy-simple | Raster 64×48 novo | preprocess completo + HTTP; SHA do SVG |
| frozen-simple | thin-neck-192-phase0.5 | Imagem preparada → core; decisões e SVG |
| frozen-medium | papagaio OpenMoji | Imagem preparada → core; decisões e SVG |
| frozen-heavy | Cubo mágico | Imagem preparada → core; decisões e SVG |
| intentional-failure | Filho escreve saída parcial e termina com erro | failed, sem download/publicação, temporários removidos |

Todos permanecem `linux_status=not_executed`. Referência de core NÃO pode
ser comparada a uma segunda passagem de preprocess: comparar etapas iguais.
O teste HTTP completo do oracle exige também uma referência Windows da mesma
entrada/etapa, reutilizando artefato anterior se correspondente.

No Linux verificar estados 202/queued/processing/completed/failed, bytes
integrais, decisões exatas e tolerância numérica previamente aprovada,
sem recalibrá-la para acomodar divergências. Verificar pipes, EOF, renderer
encerrado, subprocessos órfãos e diretórios removidos. Timeout continua 600 s.
`killpg` cobre falha/timeout supervisionados, mas morte abrupta do supervisor
POSIX exige contenção do container/cgroup e confirmação de término. Um novo
supervisor local recusa recuperar processing sem essa confirmação.

## 3. O que deve ser compartilhado — decisão arquitetural, não adaptador pronto

API, dispatcher e tarefa Flex não compartilham disco. Precisam de uma única
autoridade remota para:

1. JobStore: UUID, estados existentes, perfil, prazos, token da tentativa;
2. ledger de execução: reserva global, run_id, confirmação/estado desconhecido;
3. upload temporário original e SVG integral;
4. expiração e cleanup, inclusive órfãos e execução abandonada.

Para um piloto pequeno, recomendação mínima: **Postgres privado dedicado**,
com uploads/resultados temporários em `bytea` e estado/ledger na mesma
transação. Evita introduzir já um protocolo distribuído DB+object store.
Com 16 uploads de até 16 MiB, entradas pendentes podem atingir 256 MiB:
provisionar disco considerando também resultados, WAL, backups e overhead.
Não prometer exclusão física instantânea: DELETE lógico e retenção de
WAL/backups são políticas separadas, a configurar no provedor.

Uma transação deve conferir status/token/deadline, inserir SVG completo e
marcar completed atomicamente. Em fila, input expira após 1 h; no início
renova a janela; resultado/metadata expiram 1 h após término. Input sai ao
concluir/falhar; scratch local é por tentativa. Expiração lógica NÃO libera
o slot pesado sem prova de término. Sweep periódico continua necessário
mesmo sem uploads; o acesso rejeita expirados imediatamente.

Alternativa futura: DB de metadata + object store privado com keys aleatórias,
publicação integral antes do completed, leitura cercada pelo job e GC de
órfãos. Nada de buckets públicos/URLs permanentes.

As interfaces existentes JobStore/ArtifactStore permitem substituir os
backends. **Os adaptadores Postgres/remotos e a factory de composição ainda
não estão implementados.** SQLite/LocalArtifacts são apenas locais; não
montar um diretório imaginariamente comum entre instâncias Render.

## 4. Serialização e reinício

Modelo `tools/pilot_serial_dispatch.py`:

`fila FIFO → claim exclusivo/token → ledger persistente → start_task →
run_id → aguardar término confirmado → reconciliar → próximo job`.

O teste de duas requisições simultâneas preserva IDs distintos e resultados
vinculados ao respectivo job. O modelo cobre três na fila, falha do primeiro,
timeout, reinício do dispatcher, duplicação e confirmação perdida.
**Executor desses testes é simulado, não Render real.**

Se o job expira/falha no HTTP mas a tarefa ainda está running/paused/unknown,
o próximo NÃO inicia. Se a confirmação do submit se perder, manter reserva
e exigir reconciliação; não fazer retry automático pesado.
O adapter envia apenas job_id/token com chave de idempotência estável.
O SDK declara deduplicação de 24 h; isso não substitui fencing, ledger,
confirmação de término nem resolve por si só um dispatch ambíguo.

Restart retoma run_id persistido, sem redespachar. Mensagem duplicada não
reescreve resultado completo. Domínio completed também não libera capacidade
enquanto o processo remoto permanece ativo.
Não executar supervisor local e dispatcher remoto sobre a mesma fila.
Concorrência inicial permanece **1 global**, independentemente do paralelismo
oferecido pelo provedor. Recuperação cloud ainda requer teste real de queda
do container e reconciliação, não apenas testes de objetos Python.

## 5. Render Workflows Flex — revisão da implementação

Alvo: API privada + um dispatcher serial + Workflow Service Flex + store
compartilhado. A task `vectorize_private` tem timeout 600 s e zero retries.
Até 1 CPU/4 GB; não usar 512 MiB como orçamento seguro diante do pico
Windows observado de aproximadamente 459 MiB, além do SDK/worker.
Medir RSS total e CPU da task real; não otimizar algoritmo neste piloto.

SDK fixado em `api/requirements-workflows.txt`: `render==1.2.0`.
Correção infra: Retry exige `wait_duration_ms`, mesmo com `max_retries=0`;
1000 ms não ativa retry. `start_task` usa idempotency_key; o adapter consulta
`get_task_run` e normaliza enum de status.
Teste offline usou a classe real/registro local e transporte mockado, com
conexão de rede proibida. NÃO chamou `app.start()` nem API da conta.

Task args têm limite 4 MB; uploads de 16 MiB ficam no store, jamais nos args.
Retorno contém só job_id. Inputs/retornos da plataforma têm retenção de 30
dias; não enviar imagens, SVGs ou segredos nesses campos/logs.
Workflows não recebe HTTP público na task; API é serviço separado.

### Configuração e comandos

| Variável | Situação |
| --- | --- |
| CHROMAPATH_JOBS_ROOT/TOKEN/PROFILE | Implementadas no protótipo local; token secreto, perfil explícito |
| CHROMAPATH_ORACLE_RUNTIME / CHROMAPATH_ORACLE_NODE | Existentes; apontar somente para runtime Linux posteriormente homologado |
| CHROMAPATH_PRIVATE_PILOT_AUTHORIZED=1 | Guard do entrypoint; NÃO configurar antes da autorização |
| CHROMAPATH_PILOT_COMPONENTS_FACTORY=module:callable | Guard implementado; factory real ainda falta |
| RENDER_API_KEY | SDK do dispatcher; manter como secret, não em args/bundle |
| DSN do store, task_slug | A definir na futura factory; ainda não são configuração cloud pronta |

Build Python reproduzível:
`python -m pip install --require-hashes -r deploy/requirements-linux.lock`.
Workflow adiciona `python -m pip install -r api/requirements-workflows.txt`;
essa dependência opcional ainda não tem lock completo Linux validado.
O build Linux Node/Sharp/Rust ainda é gate aberto, não comando homologado.

API **local** mantém `python -m uvicorn api.jobs_app:configured_app --factory`.
Isso usa SQLite/disco local por padrão: não é o comando remoto final.
A futura factory HTTP injeta stores remotos sem mudar os endpoints.
Workflow preparado: `python -m deploy.render_workflow`, deliberadamente
bloqueado sem autorização + factory válida.
Dispatcher é modelo/classe, sem launcher cloud pronto. Não inventar comando
de deploy antes de implementar os conectores e o entrypoint de coordenação.

### Custo indicativo — USD, consulta 06/10/2026

Flex: US$ 0,20 por CPU-hora consumida + US$ 0,05 por GB-hora de memória.
Com hipótese **não medida** de 20 jobs × 180 s × 1 CPU/1 GB, compute ≈
**US$ 0,25**. Envelope de 20 × 600 s a 1 CPU/4 GB: **US$ 1,33**.
Não são orçamento total nem promessa de latência; consumo real é faturado
por segundo e memória amostrada, não pelo pico como média.
Somar API, banco/store, retenção de args/retornos (US$ 0,25/GB),
egress, builds/plano da conta. Esses componentes não foram escolhidos;
o total permanece em aberto. Nenhum custo foi incorrido no Render.

Fontes oficiais:
[Python SDK](https://render.com/docs/workflows-sdk-python),
[definição das tasks](https://render.com/docs/workflows-defining),
[limites](https://render.com/docs/workflows-limits),
[Workflows](https://render.com/docs/workflows),
[preços](https://render.com/pricing).

## 6. Segurança e frontend, sem mudança de contrato

Mantidos: Bearer privado antes do multipart; 16 MiB (+ overhead multipart
limitado); PNG/JPG/JPEG/WebP validados por conteúdo; UUID aleatório 128 bits;
filename nunca é caminho de storage; diretório próprio por tentativa;
namespace isolado; resultado acessível somente completo e pelo ID correto;
falhas públicas genéricas, sem paths internos. Sem SVG de entrada.

Isso é um piloto **de um operador**, não isolamento entre contas diferentes.
Quem possui o token pode acessar jobs cujos IDs conheça. Não anunciar
ownership multiusuário. Manter token fora de logs, URLs e bundle público,
acesso privado/TLS e rate limiting no gateway quando conectado à internet.

CORS existente permanece explícito para localhost:5173/127.0.0.1:5173.
Piloto inicial pode usar esse frontend local com token fornecido em sessão,
não um site público. Uma origem hospedada diferente exige futura configuração
explícita/autorizada; não liberar `*` nem modificar silenciosamente a app.

O contrato já permite upload → job_id → queued/processing → failed/completed
→ GET result. Não gerar percentual fictício. Polling recomendado: a cada
2 s em primeiro plano, 10 s com aba oculta, respeitando Retry-After/backoff de
rede; parar nos estados terminais/404. Não é implementação nova de frontend.
Falha pode oferecer nova tentativa como **novo POST/novo ID**, não reentrega
automática de uma conversão pesada. Legado continua funcional.

## 7. Checklist exata do piloto — executar somente após os gates/autorização

Pré-condições: Linux/paridade aprovados, conectores remotos implementados,
teste real de contenção/restart concluído e autorização explícita de gasto.

1. **Subir API:** build aprovado, TLS/acesso privado, secret de operador,
   factory com stores remotos. Confirmar que POST não faz conversão.
2. **Subir executor/worker:** registrar workflow guardado e iniciar um
   dispatcher; perfil oracle explícito, 600 s, zero retries, slot global 1.
3. **Configurar armazenamento:** DSN privado comum, schema transacional,
   permissões mínimas, TTL/sweeper ativo, nenhum mount local compartilhado.
4. **Configurar frontend:** usar UI existente/local, origem CORS permitida,
   URL da API e token só na sessão; polling 2 s e nova tentativa explícita.
5. **Health:** readiness TCP da API + GET autenticado /openapi.json 200 e
   job inexistente 404; conferir banco, dispatcher e task registrada.
   Não inventar novo /health. Workflow não tem porta HTTP de health.
6. **Primeira imagem:** enviar a entrada simples; observar 202/job_id
   imediatamente e queued → processing → completed.
7. **Fila:** dois uploads simultâneos/três pendentes; registrar no máximo
   uma task ativa, FIFO e próximo somente após término confirmado.
8. **Baixar SVG:** GET result integral, MIME/attachment e hash esperado.
   Outro ID não pode retornar esse resultado; sem token retorna 401.
9. **Pesado:** executar o caso pesado homologado, sem exceder slot;
   registrar prazo real, decisões, SVG e encerramento do renderer.
10. **Falha:** testar erro proposital, timeout, restart e duplicação;
    failed sem SVG parcial; nenhuma task órfã; fila consistente.
11. **Monitorar:** RSS conjunto, CPU, duração, fila, logs sem segredos,
    cleanup/expiração e custo real. Comparar ao orçamento antes de ampliar.
12. **Desligar:** bloquear novos uploads, pausar dispatcher, drenar ou
    cancelar tarefa e confirmar término; remover apenas recursos deste
    piloto após confirmação, limpar temporários/retirar secrets e conferir
    cobranças. Nunca liberar slot só porque o cliente desconectou.

[Health checks oficiais](https://render.com/docs/health-checks).

## Conclusão

**C — incompatibilidade do pacote runtime atual com Linux precisa ser
resolvida.** Não é rejeição da candidata nem nova regressão científica.
Receita, referências, testes de coordenação e revisão SDK estão preparados.
Execução Linux, paridade oracle e infraestrutura compartilhada cloud não
estão validadas. Próxima ação: fornecer/autorizar um ambiente Linux; depois
homologar portabilidade sem mudar a lógica e completar stores/dispatcher real.
Somente então solicitar autorização para o piloto pago.

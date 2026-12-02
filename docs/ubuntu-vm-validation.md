# ChromaPath — validação manual no Ubuntu/VirtualBox

06/10/2026. O usuário confirmou um Ubuntu já existente no VirtualBox.
**Não instalar WSL2/Docker. Nenhum deploy ou recurso pago.**
O ambiente da VM ainda precisa ser identificado; nenhum comando deste guia
foi executado nela. O primeiro ponto de parada é o inventário da seção 1.

## Pacote a transferir, não clone desatualizado

Windows: `outputs/backend-investigation/ubuntu-vm/ChromaPath-ubuntu-validation.zip`
e seu `.zip.sha256`. Gerados por `tools/export_ubuntu_validation_bundle.py`.
O ZIP leva o snapshot atual, incluindo alterações ainda não commitadas.
Um clone sozinho NÃO inclui esse estado nem as fontes/assets ignoradas no Git.
Não fazer commit/push para transferir.

Inclui Python/API originais, ferramentas de validação VM, testes selecionados,
locks, fontes Rust exatas do fitter/visioncortex/flo_curves, WASM congelado,
licenças e quatro referências (legado + oracle simples/médio/pesado).
Não inclui .git, tokens, contas, .venv Windows, node_modules Windows, PE/.exe
Windows, nem o corpus 54+12 completo. Os exemplos já aprovados são referências
selecionadas, não um novo gate. Há um manifesto SHA-256 por arquivo.

Copiar os **dois arquivos** para a pasta pessoal do usuário dentro do Ubuntu,
por pasta compartilhada, pendrive ou transferência de arquivo.
Extrair no disco Linux, NÃO executar na pasta vboxsf/compartilhada: ela pode
ter permissões/noexec/semântica de filesystem diferentes. Não é preciso
acesso de rede entre Windows e VM para o protótipo; tudo fica em localhost.
Para compilar/instalar dependências, a VM precisa de acesso à internet.

## 1. Primeiro passo manual — inventário e PARADA

Abra um terminal **dentro do Ubuntu** e execute:

```bash
cat /etc/os-release
uname -m
python3 --version
command -v python3.12 || true
free -h
df -h "$HOME"
command -v rustup || true
```

Envie essa saída antes de instalar dependências. Os comandos abaixo foram
preparados para **Ubuntu 24.04 x86_64 / Python 3.12**. Se a versão/arquitetura
for outra, não adicionar PPAs, substituir Python ou atualizar Ubuntu para
forçar o roteiro; primeiro ajustar somente o empacotamento ao inventário.
Sugestão operacional: 4 GiB de RAM na VM e alguns GiB livres para builds;
não mudar configuração VirtualBox sem conferir recursos do host.
Um worker pesado permanece 1, independentemente de CPUs da VM.

## 2. Depois da confirmação do inventário: extrair e verificar

Os dois arquivos devem estar em `$HOME` com os nomes exatos:

```bash
cd "$HOME"
sha256sum -c ChromaPath-ubuntu-validation.zip.sha256
unzip -n ChromaPath-ubuntu-validation.zip -d chromapath-vm
cd "$HOME/chromapath-vm/ChromaPath-validation"
python3 -m tools.ubuntu_vm.verify_bundle
```

Se unzip não existir, instalar `sudo apt-get install unzip`.
Usar destino novo; `-n` não sobrescreve arquivos preexistentes. Se houver
snapshot diferente ali, criar outro destino e não apagar trabalho do usuário.
Se qualquer hash falhar, parar. O checksum do ZIP deve ser comparado também
ao fornecido no Windows, não só ao sidecar transferido junto.

## 3. Dependências e build — somente na VM, após seção 1

Para Ubuntu 24.04 confirmado:

```bash
sudo apt-get update
sudo apt-get install -y build-essential ca-certificates curl xz-utils unzip python3.12 python3.12-venv libglib2.0-0t64 libgl1
cd "$HOME/chromapath-vm/ChromaPath-validation"
bash deploy/ubuntu-vm-setup.sh
```

O script cria `.venv-linux`, verifica o snapshot, instala o lock Python com
hashes e roda pip check. Instala Node **24.14.1** oficial em `.linux-tools`,
verifica o SHA do tarball Linux e usa npm ci/lock/Sharp **0.35.4**.
Não atualiza Sharp para o release mais novo nem usa libvips global.

Se Rustup não existir, o script baixa o instalador oficial e **para**:

```bash
less .linux-tools/rustup-init.sh
sh .linux-tools/rustup-init.sh -y --profile minimal --default-toolchain 1.90.0
source "$HOME/.cargo/env"
bash deploy/ubuntu-vm-setup.sh
```

Rust é instalado no usuário normal, sem sudo. O script fixa toolchain
**1.90.0** e compila o fitter com `cargo build --locked` em modo debug
(como o fitter Windows original). Usa as fontes/locks exportados, não
visioncortex mais recente nem um novo algoritmo.
O binário ELF é copiado para `runtime/linux-validation/fitter.exe`:
a extensão mantém o caminho que o core existente espera; **o conteúdo é
Linux ELF, não PE Windows**. Não substituir `runtime/frozen-oracle`.
O WASM aprovado é reutilizado byte a byte — não precisa ser recompilado
por sistema operacional.

### Ponto de parada obrigatório: renderer

Ao final, `validation-results/runtime-check.json` registra Python, UID,
Node e diferenças completas de `sharp.versions` contra o Windows.
**Saída 2 = diferença/bloqueio, NÃO aprovação parcial do oracle.**
Se faltar/trocar uma biblioteca, mesmo aparentemente específica de plataforma,
envie o JSON e o erro; não remover keys, alterar provenance.json ou relaxar
a checagem. Não podemos pressupor que os bundles libvips das plataformas
tenham dicionários/versionamento idênticos.

`tools/ubuntu_vm/runtime.py` é uma sonda explícita: registra/verifica hashes
dos ELF novos e do snapshot, conservando o WASM e código originais.
Seu manifesto diz `approved_for_production=false`. A produção não lê esse
manifesto e continua com sua verificação original. Regras, métricas,
supersampling, perturbações e HTTP não foram adaptados à VM.

Fontes oficiais:
[instalação Rust](https://rust-lang.org/tools/install/),
[Sharp e dependências por plataforma](https://sharp.pixelplumbing.com/install/),
[checksum Node 24.14.1](https://nodejs.org/dist/v24.14.1/SHASUMS256.txt).

## 4. Validar Python e Rust, sem executar gate

Após dependências instaladas, no mesmo terminal:

```bash
source .venv-linux/bin/activate
export PATH="$PWD/.linux-tools/node-v24.14.1-linux-x64/bin:$PATH"
mkdir -p validation-results
python -B -m unittest discover -s tests -v > validation-results/python-tests.log 2>&1
cargo +1.90.0 test --locked --manifest-path tools/fit_terms_probe/Cargo.toml --target-dir .linux-tools/fitter-target > validation-results/fitter-tests.log 2>&1
cargo +1.90.0 test --locked --manifest-path outputs/backend-investigation/junction-representation-source-final/visioncortex-0.8.10/Cargo.toml --target-dir .linux-tools/visioncortex-target > validation-results/rust-tests.log 2>&1
tail -n 12 validation-results/python-tests.log
tail -n 12 validation-results/fitter-tests.log
tail -n 20 validation-results/rust-tests.log
```

Executar uma linha por vez; se falhar, parar e mandar o respectivo log.
A suíte Python incluída é **selecionada**, não os 301 testes/corpus do
workspace inteiro. Esperados skips explícitos: contenção Windows Job Object
e recusa de chamar host Windows de Linux. Não contar esses skips como prova
de contenção POSIX. Rust inclui unit tests/doctests reais; comparar contagens
e resultados aos registros Windows (131 + 2 + 1), não presumir sucesso.
Morte abrupta do supervisor ainda requer auditoria Linux/cgroup específica.

## 5. Referências de core e legado

Legado pode ser testado mesmo se o renderer oracle tiver bloqueado:

```bash
python -B -m tools.ubuntu_vm.parity legacy-simple
python -B -m tools.ubuntu_vm.http_check legacy
```

Para o oracle, **só continuar se runtime-check renderer_exact=true**:

```bash
python -B -m tools.ubuntu_vm.parity frozen-simple
python -B -m tools.ubuntu_vm.parity frozen-medium
python -B -m tools.ubuntu_vm.parity frozen-heavy
python -B -m tools.ubuntu_vm.http_check frozen-oracle
```

Uma linha por vez. Qualquer saída diferente de zero ou `passed=false`:
parar e mandar o resultado. Não ajustar tolerância/candidata.

Core recebe a mesma imagem preparada e filter_speckle da referência;
NÃO faz segundo preprocess. Compara bytes do SVG, fit/controles/registro,
27 realizações, scores, rankings, comparação pareada, winner e fallback,
**sem tolerância nova**. O HTTP simples usa a referência Windows da MESMA
etapa completa já existente e verifica fila e worker separados.
Transporte oracle permanece o por-faixas exato/128/cache-off da app privada.

O caso pesado pode levar minutos; timeout do worker permanece 600 s.
Os três core cases são executados serialmente, não um novo benchmark/gate.
Resultados e logs: `validation-results/`. Não declarar paridade Render
porque essa prova local passou; infraestrutura remota ainda é outro gate.

## 6. Subir o protótipo manualmente, se os gates locais acima passarem

Terminal 1 (API só localhost, token efêmero não embutido no frontend):

```bash
cd "$HOME/chromapath-vm/ChromaPath-validation"
source .venv-linux/bin/activate
export CHROMAPATH_JOBS_ROOT="$PWD/.vm-jobs"
export CHROMAPATH_JOBS_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export CHROMAPATH_JOBS_PROFILE=frozen-oracle
mkdir -p .vm-jobs
umask 077
printf '%s' "$CHROMAPATH_JOBS_TOKEN" > .vm-jobs/operator-token
python -m uvicorn api.jobs_app:configured_app --factory --host 127.0.0.1 --port 8000
```

Terminal 2 (único worker, mesmo disco Linux, sem processo concorrente):

```bash
cd "$HOME/chromapath-vm/ChromaPath-validation"
source .venv-linux/bin/activate
export CHROMAPATH_JOBS_ROOT="$PWD/.vm-jobs"
export CHROMAPATH_JOBS_TOKEN="$(cat .vm-jobs/operator-token)"
export CHROMAPATH_JOBS_PROFILE=frozen-oracle
python -B -m tools.ubuntu_vm.worker --allow-oracle
```

Terminal 3:

```bash
cd "$HOME/chromapath-vm/ChromaPath-validation"
source .venv-linux/bin/activate
export CHROMAPATH_JOBS_TOKEN="$(cat .vm-jobs/operator-token)"
curl -i -H "Authorization: Bearer $CHROMAPATH_JOBS_TOKEN" http://127.0.0.1:8000/jobs/nonexistent
curl --fail -H "Authorization: Bearer $CHROMAPATH_JOBS_TOKEN" -F file=@validation-references/frozen-simple.png http://127.0.0.1:8000/jobs -o validation-results/submission.json
task_job_id="$(python -c 'import json; print(json.load(open("validation-results/submission.json"))["job_id"])')"
curl --fail -H "Authorization: Bearer $CHROMAPATH_JOBS_TOKEN" "http://127.0.0.1:8000/jobs/$task_job_id"
```

Repetir apenas GET até completed/failed (aproximadamente a cada 2 s).
queued/processing são normais; não reenviar POST para consultar.
Quando completed:

```bash
curl --fail -H "Authorization: Bearer $CHROMAPATH_JOBS_TOKEN" "http://127.0.0.1:8000/jobs/$task_job_id/result" -o validation-results/http-manual.svg
cmp validation-results/http-manual.svg validation-references/frozen-simple.svg
```

404 no ID inexistente é esperado; sem token dá 401; resultado prematuro dá
409. Para testar legado manual, terminar worker/API e reiniciar os DOIS
com PROFILE=legacy e worker sem --allow-oracle; não misturar perfis.
Não usar --reload/múltiplos workers nem abrir firewall/porta da VM.

## 7. Falhas, cleanup e devolução de evidências

Os testes de jobs incluídos exercitam filho que grava SVG parcial e falha,
timeout supervisionado, publicação cercada por token, temporários, TTL,
IDs/filename, fila e duplicação. O modelo remoto simulado não demonstra
restart real de VM/descendentes; não testar kill abrupto indiscriminadamente.
Não apagar .vm-jobs nem forçar recover enquanto houver processamento vivo.
Ao encerrar manualmente, esperar o job terminar e então Ctrl+C em worker/API.

Envie primeiro o inventário e, nas etapas seguintes, os arquivos/logs que
falharem. Ao concluir a validação:

```bash
python -m tools.ubuntu_vm.verify_bundle
tar -czf "$HOME/ChromaPath-ubuntu-results.tar.gz" validation-results
```

Copiar esse TAR de volta ao Windows. NÃO incluir token/operator-token,
DSNs, .venv, .linux-tools ou node_modules. A verificação final detecta
mudanças nos sources do snapshot. A promoção da proveniência Linux só pode
ser discutida depois de analisar esses resultados; zero deploy/commit/push.

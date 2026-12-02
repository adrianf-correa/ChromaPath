# Ferramentas adicionais autorizadas — execução manual e isolada

## Checkpoint ATUAL — não repetir os comandos históricos abaixo

Rust adicional confirmado, APT concluído e nove pacotes com status ii na
captura dpkg. cargo-cbuild executado pelo usuário: 0.10.10+cargo-0.86.0.
O SHA do archive oficial foi confirmado antes da extração. As etapas
pendentes abaixo são HISTÓRICO, não comandos a executar novamente.

Continuar SOMENTE por docs/ubuntu-native-alignment.md: novo kit offline,
prepare.sh e devolução de prepare-report.json, fora do snapshot/runtime.
Não instalar outro Rust/apt/cargo, nem repetir testes ou executar a build ainda.

14/10/2026. O usuário respondeu "Vambora" à autorização explícita de adicionar
Rust compatível separado e ferramentas faltantes. Não autoriza trocar Rust 1.90,
alterar candidata/renderer/newline, reinstalar Ubuntu ou fazer deploy/commit/push.

## Evidência recebida e preservada

Preflight enviado pelo usuário: 282 arquivos intactos; somente aom 3.14.1/3.15.0
diverge. Somente Rust 1.90.0 instalado; não satisfaz o librsvg >=1.92. Faltam
cmake, nasm, meson, ninja, pkgconf, autoconf, automake, gperf, cargo-cbuild.
CC/C++ 15.2, Make, Perl, Git e Patch já existem e não serão reinstalados.
MemAvailable 1.799.568 KiB; disco livre 10.048.413.696 bytes. São inventário,
não mínimos suficientes medidos para a build completa. Não obrigar aumento RAM.

Plano fixado em deploy/ubuntu-build-tools.lock.json. Fontes e checksums oficiais
consultados; nenhuma ferramenta desse plano foi executada ou instalada pela
sessão Windows. Execução e resultado Ubuntu ainda dependem do usuário.

### Atualização por capturas recebidas — instalar somente os helpers pendentes

Rust 1.92.0 instalado pelo usuário; listagem posterior confirmou 1.90.0 como
active/default e 1.92.0 disponível. NÃO repetir esses dois passos.
Simulação apt recebida em duas capturas: 0 atualizados, 15 novos, 0 removidos,
202 não atualizados. As oito ferramentas e sete dependências novas tiveram
suas versões exatas registradas no lock. São planos, não instalação comprovada.

Próximo comando manual no Ubuntu, com todas as 15 versões fixadas:

```bash
sudo apt-get --no-upgrade --no-remove install cmake=4.2.3-2ubuntu2 nasm=3.01-1 meson=1.10.1-1ubuntu2 ninja-build=1.13.2-1 pkgconf=2.5.1-4 autoconf=2.72-3.1ubuntu2 automake=1:1.18.1-3build1 gperf=3.3-1 m4=1.4.21-1 autotools-dev=20240727.1build1 cmake-data=4.2.3-2ubuntu2 libjsoncpp26=1.9.6-5 librhash1=1.4.6-1.1 libpkgconf7=2.5.1-4 pkgconf-bin=2.5.1-4
```

Não usa -y: conferir novamente 0 atualizados, 15 novos e 0 removidos antes
de confirmar S. Se o plano mudar, cancelar N e reportar. Os 202 não atualizados
não são um erro e não são autorização para upgrade. Se houver versão indisponível
ou falha de download, parar; não remover os pins nem atualizar a distribuição.
Devolver a saída final. Não iniciar a compilação do renderer nesta etapa.
O restante abaixo é o roteiro histórico/condicional, não instrução para repetir.

Alternativa para não digitar/copiar o comando longo: transferir
deploy/chromapath-install-helpers.sh para a pasta pessoal Ubuntu, como os ZIPs,
e executar somente `bash ~/chromapath-install-helpers.sh`. O arquivo contém
exatamente os mesmos 15 pins e preserva a confirmação interativa do apt;
não executa Rust/build/upgrade. Se todas as versões já estiverem instaladas,
não repete instalação; se houver pacote instalado com versão diferente, para.
Script validado em sintaxe Bash no Windows, não executado como instalador.

Correção de transcrição: a captura original da simulação mostra
autotools-dev=20240727.1build1; o primeiro roteiro omitiu build1. Corrigido
acima, no lock e no helper. A primeira tentativa manual também tinha erros
em cmake/pkconf. O apt recusou essa tentativa antes de instalar. O usuário
reporta que a tentativa corrigida seguiu normalmente; conclusão final ainda
aguarda a saída do Ubuntu. Não repetir instalação, Rust ou testes anteriores.

## Primeiro passo — executar SOMENTE ESTE e devolver a saída

No terminal do Ubuntu, como usuário normal, sem sudo:

```bash
"$HOME/.cargo/bin/rustup" toolchain install 1.92.0-x86_64-unknown-linux-gnu --profile minimal --no-self-update
```

Adiciona uma toolchain VERSIONADA ao lado de 1.90. Não usa rustup update,
rustup default ou rustup override; não instala nightly/Docs/Clippy e não
atualiza o próprio rustup. O instalador oficial valida seus downloads.
Não substitui o fitter Linux já compilado nem modifica o venv/pipeline.

Se houver falha, parar e enviar saída. Não apagar caches ou toolchains,
não usar sudo e não substituir por stable/latest. Se já estiver instalada,
não repetir instalação: confirmar a versão disponível.

Fonte: [Toolchains versionadas](https://rust-lang.github.io/rustup/concepts/toolchains.html)
e [supressão de self-update](https://rust-lang.github.io/rustup/basics.html).

## Etapas seguintes preparadas — aguardar confirmação do primeiro passo

Cada bloco é um comando separado; esperar terminar antes do próximo.
Depois da instalação, conferir a versão adicional:

```bash
"$HOME/.cargo/bin/rustup" run 1.92.0-x86_64-unknown-linux-gnu rustc --version
```

Esperado: rustc 1.92.0 (ded5c06cf 2025-12-08).

Conferir que 1.90 continua instalado e permanece padrão; não ajustar o default:

```bash
"$HOME/.cargo/bin/rustup" toolchain list
```

Preparar SOMENTE a simulação das ferramentas Ubuntu, sem sudo e sem instalar:

```bash
apt-get --simulate --no-upgrade --no-remove install cmake nasm meson ninja-build pkgconf autoconf automake gperf
```

Devolver a saída antes de instalar. Fixar/registrar versões candidatas e todas
as dependências novas do plano nativo. Se a simulação indicar upgrade de algum
pacote existente ou remoção, parar: --no-upgrade sozinho não é prova de que
dependências transitivas não mudariam. Não usar upgrade/dist-upgrade/full-upgrade,
não instalar Rust/Cargo do apt, libaom-dev ou libvips global. Não repetir os
pacotes já presentes. Se índices estiverem inválidos, reportar; não ampliar a
instalação para um update de distribuição.

## cargo-c: binário oficial fixado, sem compilar a ferramenta

Existe release Linux x86_64 oficial v0.10.10. O arquivo foi baixado somente em
memória para análise no Windows: 49.958.710 bytes, SHA-256
`11b9ac271b3ac1a429acb62e0c346affe7e75be67af74f5bd61f9ae45a76f82d`.
Contém exatamente cargo-capi, cargo-cbuild, cargo-cinstall e cargo-ctest,
quatro ELF64 x86_64 sem PT_INTERP. Não declarar execução compatível até rodar
o --version na VM. A versão 0.10.10 atende o mínimo declarado pelo librsvg.

Preferir esse binário em `$HOME/chromapath-build-tools/cargo-c-0.10.10`, uma
pasta nova; evitar cargo install global, recompilação do helper e libssl-dev.
Isso reduz trabalho/caches adicionais, sem alegar redução de RAM já medida.
Referências: [release oficial](https://github.com/lu-zero/cargo-c/releases/tag/v0.10.10)
e [requisitos cargo-c](https://github.com/lu-zero/cargo-c#installation).

**Somente depois de confirmar os passos anteriores**, criar a pasta nova:

```bash
mkdir "$HOME/chromapath-build-tools"
```

Se já existir, parar e inspecionar; não apagar nem substituir. Criar o prefixo:

```bash
mkdir "$HOME/chromapath-build-tools/cargo-c-0.10.10"
```

Baixar somente o asset fixado, sem pipe para executar scripts:

```bash
curl --fail --location --proto '=https' --tlsv1.2 https://github.com/lu-zero/cargo-c/releases/download/v0.10.10/cargo-c-x86_64-unknown-linux-musl.tar.gz -o "$HOME/chromapath-build-tools/cargo-c-0.10.10/cargo-c-linux-x64.tar.gz"
```

Conferir checksum; só seguir com OK:

```bash
printf '%s  %s\n' 11b9ac271b3ac1a429acb62e0c346affe7e75be67af74f5bd61f9ae45a76f82d "$HOME/chromapath-build-tools/cargo-c-0.10.10/cargo-c-linux-x64.tar.gz" | sha256sum -c -
```

Extrair SOMENTE os quatro nomes conhecidos, sem sobrescrever arquivos:

```bash
tar --extract --gzip --file="$HOME/chromapath-build-tools/cargo-c-0.10.10/cargo-c-linux-x64.tar.gz" --directory="$HOME/chromapath-build-tools/cargo-c-0.10.10" --keep-old-files --no-same-owner --no-same-permissions cargo-capi cargo-cbuild cargo-cinstall cargo-ctest
```

Conferir binário do helper, não iniciar conversão:

```bash
"$HOME/chromapath-build-tools/cargo-c-0.10.10/cargo-cbuild" --version
```

Nenhuma alteração persistente de PATH, .bashrc, perfil Rust ou ambiente Python.
Build futura deverá indicar esse prefixo e o Rust adicional explicitamente,
apenas no processo de build. Não rodar a reconstrução do renderer ainda:
permanecem necessárias adaptação segura da receita e fixação dos inputs
transitivos, com todos os diretórios isolados e um processo por vez.

## Limites deste checkpoint

AOM ainda 3.15 no runtime atual; nada desse plano muda o renderer instalado.
As ferramentas são pré-requisitos, não solução nem validação de paridade.
Newline já explicado; proposta LF não autorizada e não aplicada.
Não repetir suites/conversões concluídas. Após bundle realmente alinhado,
usar o observador do kit anterior e parar no primeiro resultado divergente.

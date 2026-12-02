# Próxima etapa privada: fontes nativas fixadas — 14/10/2026

## Estado real e limites

Rust 1.92 separado, helpers Ubuntu e cargo-c 0.10.10 estão confirmados por
evidência manual. Rust 1.90 continua active/default. Não repetir instalações
ou suites anteriores. O runtime original continua com AOM 3.15.0; nenhuma
build do bundle alinhado foi executada e a paridade do oracle permanece pendente.

Kit novo, fora do snapshot e dos dois ZIPs anteriores:
`outputs/backend-investigation/ubuntu-vm/native-alignment-20261014/ChromaPath-native-inputs.zip`.

Contém os 38 inputs da receita/fonte/patches oficiais com hashes e as 350
dependências de registro do Cargo.lock do librsvg 2.62.91, verificadas pelos
checksums já presentes nesse lock. AOM 3.14.1 é a única versão nativa diferente
da receita Linux original; os outros 27 números coincidem com o Windows frozen.

Somente a etapa de PREPARAÇÃO é liberada neste checkpoint. O launcher de build
é condicional: a preparação Linux e a adaptação de flags devem ser revisadas
antes de fornecer seu comando. Não executar recipe-draft.sh diretamente.

## Execução manual AGORA — quatro comandos curtos

Copiar o ZIP e seu `.zip.sha256` para a Pasta Pessoal do Ubuntu (`/home/adrian`).
Não copiá-los por cima do projeto; não substituir nenhum ZIP antigo.
Cada bloco é um comando separado, esperando terminar antes do próximo.

```bash
cd
```

```bash
sha256sum -c ChromaPath-native-inputs.zip.sha256
```

Somente seguir se aparecer `ChromaPath-native-inputs.zip: OK`.

```bash
unzip -n ChromaPath-native-inputs.zip -d native-kit
```

```bash
bash ~/native-kit/prepare.sh
```

Usa `.venv-linux/bin/python` já existente. Não pede sudo, não baixa nada,
não instala ferramentas, não compila C/Rust, não converte imagens, não inicia
API/worker e não ativa um renderer. Cria somente a NOVA pasta
`/home/adrian/chromapath-native-alignment-20261014`; se já existir, recusa
sobrescrever. Não remover essa pasta para contornar falhas: enviar a mensagem.

Verifica o kit, os 282 arquivos protegidos, os binários já validados, os
helpers fixados e as toolchains existentes. Extrai dependências Rust para
vendor privado, aplica ao fonte do librsvg somente os três patches já presentes
na receita upstream e executa `cargo update --workspace --offline` com acesso
exclusivo às versões vendorizadas do lock original. Recusa qualquer
adição/atualização de dependência; remoções por desativação das mesmas features
upstream são registradas. Cargo.lock efetivo fica explicitamente hash-fixado.

**Parar e devolver a saída e o arquivo**
`/home/adrian/chromapath-native-alignment-20261014/prepare-report.json`.
Se falhar na resolução Cargo, devolver também `prepare-cargo.log` da mesma pasta.
Não executar comandos de instalação/upgrade como tentativa de correção.

O caminho acima é fora de `validation-results`, intencionalmente, para não
confundir o novo relatório com o preflight antigo. Não há obrigação de subir
RAM: a preparação registra disco/RAM atuais; capacidade para build pesada
ainda não foi medida. Nenhum mínimo presumido é declarado.

## Receita adaptada, ainda não executada

Base oficial: [commit do bundle](https://github.com/lovell/sharp-libvips/tree/6e5971d333377743163edc3ad9e5d0b897abcbc9).
SHA do posix.sh original:
`230a0b344ba78116c8dd230383141b1d3498fceeb8f5320c0b573ebf67a61267`.

Adaptações operacionais registradas no recibo, sem mudar versões adicionais,
features/formats, otimizações de desenho, algoritmos ou parâmetros científicos:

- `/root`, `/deps`, `/target`, `/packaging` passam a subpastas privadas; paths
  Meson de share/locale/etc/var ficam relativos ao prefixo privado.
- Sem sudo, instaladores, mudanças persistentes de PATH/default, rm -rf ou
  substituição do runtime existente. Primeira build FreeType e lib não filtrada
  são preservadas, não apagadas.
- Make, Ninja/Meson, CMake e Cargo limitados a um job. Isso é concorrência de
  compilação; concorrência da fila/API continua inalterada.
- Fetch offline aceita apenas URLs cujos bytes/hashes constam do kit. Patch
  UltraHDR PR 383 foi congelado em bytes/hash, não será consultado ao compilar.
  THIRD-PARTY-NOTICES também usa o commit fixado, nunca main.
- Cargo usa o lock efetivo previamente fixado; não resolve crates atuais.
- Mapa de link diagnóstico registra participação da libaom compilada no ELF
  final; não muda implementação/otimizações. Não basta alterar versions.json.

### Revisão explícita de Rust estável antes da build

O Dockerfile upstream usa nightly flutuante e `-Zlocation-detail=none
-Zfmt-debug=none`. Rust 1.92 estável não aceita esses flags `-Z`. O plano
reutiliza 1.92 instalado, omitindo SOMENTE os dois flags de diagnóstico/size.
Preserva os profiles release de LTO/opt=z/panic=abort/codegen-units=1 e as
mesmas features da biblioteca. Não usa RUSTC_BOOTSTRAP nem instala nightly.

A [documentação oficial de fmt-debug](https://doc.rust-lang.org/nightly/unstable-book/compiler-flags/fmt-debug.html)
especifica que `none` altera formatação Debug e mensagens; não é uma opção de
MSE, supersampling ou qualidade de render. Isso NÃO torna os binários equivalentes
por suposição. O desvio deve ser revisto explicitamente; o launcher exige
`--allow-stable-diagnostic-flags` e não tem execução automática neste roteiro.

O Cargo.lock Windows completo não está nas referências recebidas; o kit
congela o lock distribuído com o MESMO librsvg, sem alegar recuperar aquele
grafo Windows desconhecido. Os compiladores e a glibc Ubuntu diferem da build
oficial Rocky Linux 8. A equivalência de pixels continua sendo prova necessária.

## Após a preparação revisada — etapas condicionais, NÃO executar agora

1. Aceitar explicitamente o desvio de flags de diagnóstico, ou parar para
   decidir um compilador fixado diferente sem instalar nada automaticamente.
2. Executar launcher privado; log completo/tempo/RSS de filho/disco e hashes
   reais ficam no scratch. Falha para a build; não mudar pins/features.
3. Confirmar ELF novo, dicionário nativo completo, prova AOM 3.14.1 pela função
   compilada e mapa de link com libaom.a. Metadata sozinha não libera runtime.
4. Revisar `native-build-report.json`. O launcher NÃO ativa o bundle e NÃO
   dispara oracle. Não substituir libvips no runtime antigo.
5. Preparar outro runtime com Sharp 0.35.4/addon existente, mesmo Node e cópias
   dos mesmos WASM/fitter. Registrar hashes reais e approved=false, verificar
   carregamento real e TODAS as 29 versões antes de fits/renders.
6. Comparar SOMENTE frozen-simple pelo observador já entregue. Na primeira
   diferença real, parar/reportar. Só se exato seguir medium e depois heavy.

Manter EOL como comparação separada em memória: nenhuma escrita pública de
SVG muda. Os 36 hashes históricos permanecem preservados. Não alterar
src/vectorize.py, candidata, renderer JS, score/MSE, sampling, HTTP ou fila.

## Verificação nesta sessão Windows

8 testes NOVOS de proteção/preparação passaram; archives/fontes/crates foram
inspecionados e checksum-fixados, nenhum crate declara MSRV acima de 1.92.
Sintaxe Bash/AST e conteúdo do ZIP são auditados antes da entrega. Isso
NÃO executa build/Linux/oracle nem substitui o relatório manual Ubuntu.

Estado: inputs preparados para avaliação offline; **não atribuir A/B/C ainda**.
Nada de deploy, commit, push ou nova serialização. Binário eventualmente
compilado no Ubuntu 26 NÃO é automaticamente portátil ao Render; glibc do
ambiente de deploy requer validação própria antes de qualquer promoção.

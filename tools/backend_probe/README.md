# Sonda interna do VTracer — somente pesquisa

**Não é um novo backend do ChromaPath. Nenhum candidato local foi aprovado.**
O produto continua usando o pacote Python `vtracer==0.6.15` sem modificações.
Ver a conclusão e as medidas em [experiments.md](../../docs/experiments.md).

## O que é reproduzido

- sdist Python 0.6.15: núcleo Rust `vtracer` 0.6.12;
- segmentação `visioncortex` 0.8.10 e todas as dependências transitivas do seu
  trecho do Cargo.lock original, incluindo versões/checksums;
- RGBA preparado pelo produto, spline, stacked, precisão de cor 5, quina 45,
  diferença de camadas 16, comprimento 4, 10 iterações, splice 45 e precisão de
  coordenadas `None`. `filter_speckle` continua vindo do pré-processamento;
- Rust compilado para WASI, executado pelo Node: não instala/substitui a extensão
  Python. O controle foi **igual byte por byte ao nativo nos 24 casos geométricos**.
  A comparação é com o retorno UTF-8 da API nativa, antes de a gravação em modo
  texto do Windows converter LF em CRLF.

A sonda usa as seis cores-chave determinísticas do original para transparência.
Se todas já existirem, falha explicitamente em vez de imitar seu fallback
aleatório. Não é uma implementação geral/substituta da API do VTracer.

`src/main.rs` serializa os caminhos e também salva o mapa de regiões **antes**
do ajuste de curvas. `visioncortex-0.8.10-experiment.patch` adiciona logs de merge
e dois candidatos independentes em `BuilderImpl::stage_2`. Sem variável de
candidato, só há observação; os critérios originais permanecem.

Os trechos derivados do VTracer e do visioncortex são acompanhados das respectivas
licenças MIT neste diretório. Arquivos completos, binários, compilador e imagens
ficam em `outputs/`, ignorado pelo Git; não versionar a árvore inteira da dependência.

## Preparação (opcional, não necessária para usar o ChromaPath)

Requer Python 3.12+, Git, Node e Sharp conforme `tools/package-lock.json`, Rust
1.90.0 com alvo `wasm32-wasip1`. Execute da raiz do repositório.

```powershell
python -m tools.backend_probe.prepare --alpha
```

Baixa somente arquivos oficiais fixados por SHA256 em `sources.json`. Não roda
instaladores nem instala pacotes Python. Recusa sobrescrever diretórios extraídos.
`--cache CAMINHO --offline --root OUTRO_DIRETORIO` permite conferir a extração e
a aplicação do patch a partir dos mesmos arquivos, sem rede. Esse modo foi testado:
fonte reconstruído idêntico após normalizar LF/CRLF.

Nesta sessão, Rust foi instalado **somente em outputs**, sem mudar PATH global.
Para repetir usando essa instalação já existente:

```powershell
$env:CARGO_HOME = (Join-Path (Get-Location) 'outputs/backend-investigation/cargo-home')
$env:RUSTUP_HOME = (Join-Path (Get-Location) 'outputs/backend-investigation/rustup-home')
$env:CARGO_TARGET_DIR = (Join-Path (Get-Location) 'outputs/backend-investigation/target')
& "$env:CARGO_HOME/bin/cargo.exe" build --manifest-path tools/backend_probe/Cargo.toml --target wasm32-wasip1 --release --locked
```

Em outra máquina, disponibilize Rust/alvo primeiro; o comando acima não instala
o compilador. A biblioteca Sharp pode ser preparada com `npm ci --prefix tools`.
Essas ferramentas são de desenvolvimento, não novas dependências de produção.

## Repetir o ensaio e observar os merges

Escolha uma pasta de saída nova para cada execução; os scripts não apagam ensaios.

```powershell
python -m tools.backend_experiment --node node --wasm outputs/backend-investigation/target/wasm32-wasip1/release/chromapath-backend-probe.wasm --output outputs/backend-investigation/geometry-repeat
```

Gera as 24 fixtures, verifica o controle nativo, executa os candidatos e mede
silhuetas, cores por região, ROIs, frestas e franja. `--seam-only` reduz a seis.
Nos casos seam, grava `control.jsonl`, `solid.jsonl`, `contact.jsonl`, SVGs,
mapas segmentados e rasterizações 4×. O pixel observado em 192px é `(20,40)`.

Para inspecionar só esse pixel, usando a entrada gerada:

```powershell
python -m tools.backend_probe.inspect --node node --wasm outputs/backend-investigation/target/wasm32-wasip1/release/chromapath-backend-probe.wasm --input outputs/backend-investigation/geometry-repeat/seam-192-phase0.5/input.rgba --size 192 192 --watch 7700 --output outputs/backend-investigation/watch-control
```

Adicionar `--patch solid-neighbour` ou `--patch boundary-contact` ativa **um** dos
candidatos rejeitados. `CHROMAPATH_PROBE_LOG` e `CHROMAPATH_WATCH` são internos ao
processo da sonda, não opções do produto.

## Versão nova em processo separado

A wheel fixa em `v1-python` é Windows x64 e fornece a API nova `Config`.
O ensaio usa os mesmos parâmetros quando equivalentes, desliga otimização e
simplificação novas e mantém o pós-processamento atual, sem retunar cores.
Watershed é uma segmentação diferente; seu `detail=128` não equivale a precisão 5.

```powershell
python -c "import sys; sys.path.insert(0,'outputs/backend-investigation/v1-python'); from pathlib import Path; from tools.backend_newversion import run; run(Path('outputs/backend-investigation/geometry-repeat'), Path('outputs/backend-investigation/alpha-repeat'), 'node')"
```

Não carregue as duas extensões na mesma sessão Python. Não faça `pip install`
da alpha no ambiente principal. O comando acima só altera o caminho de importação
daquele processo, sem modificar variáveis globais nem requirements.

## Teste específico, vermelho/verde

```powershell
python -m tools.check_backend_fringe outputs/backend-investigation/geometry-repeat/seam-192-phase0.5/control-final.png --size 192 --phase .5
python -m tools.check_backend_fringe outputs/backend-investigation/alpha-repeat/seam-192-phase0.5/watershed.png --size 192 --phase .5
```

O primeiro termina com código **1**, acusando 183,25 px² de coral externo; o
segundo termina com **0**. Não é um teste por contagem de paths/cores. Uma imagem
vazia ou sem uma das regiões principais também reprova. A métrica não aprova
silhueta, transparência nem cores: essas são regressões separadas, e a alpha
**não passou na aceitação ampla**. A suíte padrão testa o próprio detector sem
exigir Rust/Node, e não mascara o defeito atual como uma correção aprovada.

Os 12 casos anteriores podem ser repetidos com `tools.backend_regressions`:
`--baseline outputs/geometry-baseline-20260908/baseline.json --node node --output NOVA_PASTA`.
O modo controle exige igualdade dos 36 SVGs. Em um processo com a alpha carregada,
adicione `--control PASTA_DO_CONTROLE`: compara renders, cores e caminhos. Alguns
samples são locais/não públicos; não inventar ground truth vetorial para eles.

## Divisão espacial da faixa — continuação de 08/09

`visioncortex-0.8.10-local-split.patch` é aplicado **depois** do patch anterior.
Preparação em uma árvore nova: `python -m tools.backend_probe.prepare --local`
(sem `--alpha`; esta investigação não usa outro backend). Para verificar offline
a aplicação sem tocar na árvore utilizada, use `--cache outputs/backend-investigation
--offline --root outputs/backend-investigation/OUTRA_PASTA --local`.

Foram comparadas três opções, exclusivamente na sonda:

- `local-geodesic`: propagação por quatro vizinhos **dentro da região rejeitada**,
  iniciada onde ela toca regiões sólidas; menor distância primeiro, depois a
  diferença/ID que o backend já utiliza para desempatar.
- `local-contact`: mesma propagação, priorizando, nos empates de distância, o
  contato da semente com o destino numa janela 3×3; depois diferença/ID.
- `local-long`: geodésico, mas apenas quando a área supera o limite de speckles
  ao quadrado. Componentes pequenos ficam com a decisão original.

Só regiões folha rejeitadas e integralmente ativas podem ser repartidas. Regiões
com camadas filhas, furos registrados ou soma residual diferente são excluídas.
Destinos precisam ser sólidos e ter área pelo menos igual à origem, preservando
a ordem da fila por áreas. Caso algum pixel não alcance uma semente, toda a
operação volta ao merge original. Filtro zero não ativa a divisão.

Uma busca independente verifica que todos os pixels reassociados se ligam ao
destino; contagens verificam cobertura exata. **Isso não preserva automaticamente
a conectividade semântica do desenho:** o contraexemplo thin-neck perde sua ponte.
Não interpretar `attached=true` no log como aprovação de topologia final.

```powershell
python -m tools.backend_experiment --local --node node --wasm outputs/backend-investigation/target-local/wasm32-wasip1/release/chromapath-backend-probe.wasm --output outputs/backend-investigation/local-geometry-repeat
python -m tools.backend_experiment --local --counterexamples --node node --wasm outputs/backend-investigation/target-local/wasm32-wasip1/release/chromapath-backend-probe.wasm --output outputs/backend-investigation/local-counterexamples-repeat
python -m tools.backend_regressions --baseline outputs/geometry-baseline-20260908/baseline.json --node node --local-wasm outputs/backend-investigation/target-local/wasm32-wasip1/release/chromapath-backend-probe.wasm --output outputs/backend-investigation/local-regressions-repeat
```

Compilar antes, com o mesmo comando da preparação e
`CARGO_TARGET_DIR=outputs/backend-investigation/target-local`. A comparação real
gera novamente os 36 SVGs de produção e exige igualdade com a baseline. Só depois
executa os candidatos. Não carrega a alpha nem modifica o pré/pós-processamento.

`tools.local_split_contours` faz uma ablação separada: mesma partição, contorno
pixel versus spline. `CHROMAPATH_TRACE_MODE=pixel` só é consumido pela sonda; não
é recomendação de configuração do produto. A máscara RGBA precisa ser idêntica
entre os dois modos. O SVG pixel zera a franja, mas perde suavidade; o spline
reintroduz 5,0625 / 10,0625 / 20,125 px² nas fases 0,5 do candidato conservador.

Aceitação ampla (atualmente termina com **exit 1**, candidato rejeitado):

```powershell
python -m tools.local_split_acceptance outputs/backend-investigation/local-geometry-repeat/report.json outputs/backend-investigation/local-counterexamples-repeat/report.json --variant long
```

O gate usa a topologia da referência para não tratar a remoção do falso anel
coral como regressão; separa mapa segmentado de SVG renderizado. Também mede
silhueta máxima, cobertura local e franja. Nenhum dos três candidatos passou.

Testes opcionais que executam Rust de verdade, além dos testes Python usuais:

```powershell
$env:CHROMAPATH_TEST_NODE = 'node'
$env:CHROMAPATH_LOCAL_WASM = 'outputs/backend-investigation/target-local/wasm32-wasip1/release/chromapath-backend-probe.wasm'
python -m unittest discover -s tests -v
```

Sem essas variáveis, somente os três testes de integração são explicitamente
ignorados. Os demais testes do detector/topologia continuam rodando. Suíte verde
valida ferramentas e controles, **não aprova o patch**: o gate de aceitação
continua vermelho. O fonte original e o patch local foram reconstruídos offline
e comparados, sem substituir o pacote Python instalado.

## Proteção de traços — continuação de 09/09

`visioncortex-0.8.10-stroke-guard.patch` vem depois dos dois patches anteriores.
Só a sonda conhece esses modos; o backend instalado não é alterado.
Todos partem de `local-long`, com o mesmo limite de área e a mesma partição.
Depois de simular a distribuição, um veto cancela **a operação inteira** e
retoma o merge original. Não cria camadas, não preserva speckles por exceção
e não garante por si só a topologia final.

- `local-guard-adjacent`: procura a mesma região nos dois lados de um pixel,
  nos eixos horizontal/vertical, com alcance de um pixel.
- `local-guard-span`: mesma regra, atravessando até dois pixels em cada sentido
  dentro da origem. Para na primeira região diferente da origem; não salta
  outros clusters ou sai da imagem.
- `local-guard-diagonal`: alcance dois, incluindo diagonais. Protege mais
  contraexemplos, mas veta cantos da seam e reintroduz quase toda a franja.
- `local-guard-barrier`: eixos/alcance dois; aceita também IDs diferentes com
  `Cluster::color()` exatamente igual (média RGBA atual), reconhecendo uma linha
  que separa interior e exterior de mesma cor. Não compara por Delta E,
  não muda quantização e não altera a paleta. Ambos os lados precisam ser
  destinos sólidos elegíveis. Não é uma regra específica para branco/azul.

O log `local_veto` registra origem, pixel, lados, direção, alcance e se os IDs
são diferentes. `audit_split_events` conta vetos separadamente dos splits.
Os três modos prévios e o controle continuam inalterados.

`barrier` foi o melhor compromisso entre ponte/contorno fechado e seam, **mas
reprovou 10 dos 54 casos controlados**. Preserva a ponte de 96px e a elipse
de 192px exatamente como o controle; mantém coral zero na segmentação das
seis seams. Ainda fragmenta contornos abertos da vaca, piora linhas e conserva
o resíduo pós-spline. Não integrar e não avançar para ajuste de curvas ainda.

Reprodução, com os runtimes indicados acima e diretórios de saída novos:

```powershell
python -m tools.backend_probe.prepare --guards --offline --cache outputs/backend-investigation --root outputs/backend-investigation/OUTRA_ARVORE
```

Esse comando verifica a reconstrução; o manifesto Cargo continua apontando
para `outputs/backend-investigation/visioncortex-0.8.10`. Para construir do zero,
prepare com `--guards` nessa raiz (somente se ela ainda não contiver fontes),
ou ajuste explicitamente o caminho experimental do manifesto para a árvore nova.
Não aplicar novamente patches a uma árvore já modificada.
Compilar com o comando anterior, usando
`CARGO_TARGET_DIR=outputs/backend-investigation/target-guard-barrier`.

```powershell
python -m tools.backend_experiment --guards --node node --wasm outputs/backend-investigation/target-guard-barrier/wasm32-wasip1/release/chromapath-backend-probe.wasm --output outputs/backend-investigation/guard-geometry-repeat
python -m tools.backend_experiment --guards --counterexamples --node node --wasm outputs/backend-investigation/target-guard-barrier/wasm32-wasip1/release/chromapath-backend-probe.wasm --output outputs/backend-investigation/guard-counterexamples-repeat
python -m tools.backend_experiment --guard-stress --node node --wasm outputs/backend-investigation/target-guard-barrier/wasm32-wasip1/release/chromapath-backend-probe.wasm --output outputs/backend-investigation/guard-stress-repeat
python -m tools.backend_regressions --guards --baseline outputs/geometry-baseline-20260908/baseline.json --node node --local-wasm outputs/backend-investigation/target-guard-barrier/wasm32-wasip1/release/chromapath-backend-probe.wasm --output outputs/backend-investigation/guard-regressions-repeat
python -m tools.local_split_acceptance outputs/backend-investigation/guard-geometry-repeat/report.json outputs/backend-investigation/guard-counterexamples-repeat/report.json outputs/backend-investigation/guard-stress-repeat/report.json --variant barrier
```

A última linha deve terminar com **exit 1**. `--guard-stress` acrescenta 12
casos livres: ponte inclinada 30° e contorno curvo fino, sem mudar as 18
fixtures anteriores. Os relatórios de 09/09 estão em `guard-barrier-geometry`,
`guard-barrier-counterexamples`, `guard-barrier-stress`, `guard-barrier-regressions`.
As pastas `guard-*` sem `barrier` guardam a rodada inicial de três vetos.

Testes opcionais de pesquisa (os oito testes WASI requerem os dois binários
configurados; o mesmo binário final satisfaz ambos):

```powershell
$env:CHROMAPATH_TEST_NODE = 'node'
$env:CHROMAPATH_LOCAL_WASM = 'outputs/backend-investigation/target-guard-barrier/wasm32-wasip1/release/chromapath-backend-probe.wasm'
$env:CHROMAPATH_GUARD_WASM = $env:CHROMAPATH_LOCAL_WASM
python -m unittest discover -s tests -v
```

63 testes passaram com as integrações habilitadas. Os testes documentam tanto
a ponte preservada como a franja que retorna no candidato diagonal; verde
significa controles válidos, não aceitação do backend experimental.

## Continuidade aberta — ensaio concluído em 10/09

Preparar uma árvore nova com `--open-strokes` aplica os quatro patches na
ordem correta, incluindo `visioncortex-0.8.10-open-strokes.patch`. Mesmas
restrições de diretório/manifesto acima; nenhuma dependência do produto muda.

O patch oferece contexto somente leitura (`--context` na sonda) e cinco
candidatos derivados de `barrier`:

- `chain`: preserva o merge original quando seu destino é fino;
- `ring`: preserva origens que separam um furo do complemento 4-conectado;
- `open`: os dois anteriores combinados (devolve a franja; rejeitado);
- `ribbon2` e `ribbon`: barreira fechada + origem alongada, com razão principal
  2:1 ou 4:1 por segundos momentos, e destino original com área interior menor
  que a área da origem. Não usam tolerância de cor nova.

O nome `open` é um candidato de pesquisa, não significa aprovação ou publicação.
`ribbon` recupera linhas e laterais da vaca, mas piora silhuetas de seam e
reprova seis dos 54 casos. A proteção olha só o alongamento da origem; a
continuidade geométrica com o destino ainda não está demonstrada.

Os relatórios em `ribbon-{geometry,counterexamples,stress,regressions}` usaram
`target-open-ribbon`. A sonda final em `target-open-ablation` adiciona uma
intervenção opcional para diagnóstico, com o mesmo comportamento normal.
Compilar como acima, usando `CARGO_TARGET_DIR` apontando para o destino escolhido.

```powershell
python -m tools.backend_probe.prepare --open-strokes --offline --cache outputs/backend-investigation --root outputs/backend-investigation/NOVA_ARVORE
python -m tools.backend_experiment --open-strokes --node node --wasm outputs/backend-investigation/target-open-ablation/wasm32-wasip1/release/chromapath-backend-probe.wasm --output outputs/backend-investigation/open-geometry-repeat
python -m tools.backend_experiment --open-strokes --counterexamples --node node --wasm outputs/backend-investigation/target-open-ablation/wasm32-wasip1/release/chromapath-backend-probe.wasm --output outputs/backend-investigation/open-counterexamples-repeat
python -m tools.backend_experiment --open-strokes --guard-stress --node node --wasm outputs/backend-investigation/target-open-ablation/wasm32-wasip1/release/chromapath-backend-probe.wasm --output outputs/backend-investigation/open-stress-repeat
python -m tools.backend_regressions --open-strokes --baseline outputs/geometry-baseline-20260908/baseline.json --node node --local-wasm outputs/backend-investigation/target-open-ablation/wasm32-wasip1/release/chromapath-backend-probe.wasm --output outputs/backend-investigation/open-regressions-repeat
python -m tools.local_split_acceptance outputs/backend-investigation/open-geometry-repeat/report.json outputs/backend-investigation/open-counterexamples-repeat/report.json outputs/backend-investigation/open-stress-repeat/report.json --variant ribbon
```

O último comando retorna **exit 1**. `tools.open_stroke_audit --output NOVO_JSON`
audita os relatórios salvos sob os nomes `ribbon-*` (não renomeia os relatórios
de uma repetição). `--root` escolhe outra raiz com a mesma estrutura. As ROIs
da vaca são diagnósticas, verificam as dimensões da amostra e não são regras
do backend nem prova de fidelidade global.

Contexto e ablação:

```powershell
python -m tools.open_stroke_context --node node --wasm outputs/backend-investigation/target-open-ablation/wasm32-wasip1/release/chromapath-backend-probe.wasm --output outputs/backend-investigation/context-repeat --modes control barrier ribbon
```

Esse diagnóstico usa as entradas preparadas da rodada `guard-barrier-*` e os
quatro pixels registrados. A janela 13×13 guarda IDs antes/depois e metadados;
origens >4096 pixels não têm a lista inteira copiada (`source_complete=false`).
`proposal` não implica aceitação; `accepted` sim. Em `whole`, `deepen=true`
preserva camada, mesmo que o mapa de IDs seja atualizado.

Em `tools.backend_probe.inspect`, `--skip-source ID` exige `--context`, `--watch`
e um `--patch local-*`. A opção volta ao merge original só para uma origem,
para testar causalidade. Nunca usar IDs como regra geral ou nos ensaios de
aceitação. Desativar apenas a origem 3866 da fixture thin-lines recuperou o
pixel posterior (164,138), confirmando a cascata iniciada por quatro pixels
transferidos ao fundo. Essa ablação não torna o SVG inteiro igual ao controle.

Para todos os testes, além das variáveis anteriores:

```powershell
$env:CHROMAPATH_LOCAL_WASM = 'outputs/backend-investigation/target-open-ablation/wasm32-wasip1/release/chromapath-backend-probe.wasm'
$env:CHROMAPATH_GUARD_WASM = $env:CHROMAPATH_LOCAL_WASM
$env:CHROMAPATH_OPEN_WASM = $env:CHROMAPATH_LOCAL_WASM
python -m unittest discover -s tests -v
```

Com Node configurado, 71 testes passaram, incluindo 14 integrações opcionais.
Sem as variáveis, 14 ficam explicitamente ignorados. Verde valida instrumentos
e comportamentos medidos, não aprova os seis casos geométricos reprovados.

## Continuidade do apoio — resultados de 10/09, fechamento em 14/09

`--continuity` na preparação aplica os cinco patches na ordem, incluindo
`visioncortex-0.8.10-continuity.patch`. Nenhum pacote Python é instalado.

```powershell
python -m tools.backend_probe.prepare --continuity --offline --cache outputs/backend-investigation --root outputs/backend-investigation/continuity-source-repeat
```

O comando acima reconstrói o fonte para conferência. O manifesto da sonda aponta
para `outputs/backend-investigation/visioncortex-0.8.10`, não para a nova pasta:
para compilar uma extração em outro local, ajuste somente o caminho em
`[patch.crates-io]` do manifesto experimental. Não apague nem sobreponha árvores
anteriores. Na árvore atual, os cinco patches já estão aplicados; compilação
offline, com o compilador isolado descrito acima:

```powershell
$env:CARGO_TARGET_DIR = (Join-Path (Get-Location) 'outputs/backend-investigation/target-continuity-repeat')
& "$env:CARGO_HOME/bin/cargo.exe" build --manifest-path tools/backend_probe/Cargo.toml --target wasm32-wasip1 --release --offline --locked
```

Binário usado nas baterias finais: `target-continuity-candidates/wasm32-wasip1/release/chromapath-backend-probe.wasm`,
SHA256 `d677ee60f7c299d0ef0de2ab1cc55d459e2e3f552f11d87ce92b12271a6b8147`.
O fonte reconstruído em `continuity-source-check` coincide com o compilado.

Dois candidatos mantêm `ribbon`, mas acrescentam o mesmo teste 4:1 ao destino
(`local-guard-support`) ou à união deduplicada de origem/destino
(`local-guard-union`). Não usam IDs, tolerância nova de cor, raio ou spline.
São testes de forma global, não de alinhamento local de tangentes. Corrigem a
deformação das seams e preservam vaca/linhas, mas perdem detalhes nas diagonais
das junções e mantêm franja no SVG. Ambos reprovam **9 dos 54 casos**.

Repetir as baterias em pastas novas, com Node/Sharp e Python do projeto disponíveis.
A sequência usa o binário reconstruído acima em `target-continuity-repeat`;
para usar o binário final já salvo, troque esse trecho por `target-continuity-candidates`:

```powershell
$continuityWasm = 'outputs/backend-investigation/target-continuity-repeat/wasm32-wasip1/release/chromapath-backend-probe.wasm'
python -m tools.backend_experiment --continuity --node node --wasm $continuityWasm --output outputs/backend-investigation/continuity-geometry-repeat
python -m tools.backend_experiment --continuity --counterexamples --node node --wasm $continuityWasm --output outputs/backend-investigation/continuity-counterexamples-repeat
python -m tools.backend_experiment --continuity --guard-stress --node node --wasm $continuityWasm --output outputs/backend-investigation/continuity-stress-repeat
python -m tools.backend_regressions --continuity --baseline outputs/geometry-baseline-20260908/baseline.json --node node --local-wasm $continuityWasm --output outputs/backend-investigation/continuity-regressions-repeat
python -m tools.local_split_acceptance outputs/backend-investigation/continuity-geometry-repeat/report.json outputs/backend-investigation/continuity-counterexamples-repeat/report.json outputs/backend-investigation/continuity-stress-repeat/report.json --variant union
```

O gate retorna **exit 1**, não aprovação. `--variant support` também reprova.
Os comparadores `barrier`/`ribbon` foram conferidos com os da rodada anterior;
os 36 SVGs do produto permanecem byte a byte iguais. Para auditar os relatórios
salvos com os nomes fixos `continuity-*` (não as pastas `*-repeat`):

```powershell
python -m tools.open_stroke_audit --continuity --output outputs/backend-investigation/continuity-audit-repeat.json
```

### Ablação específica e contexto

`tools.continuity_ablation` usa a fixture já salva em
`ribbon-geometry/seam-192-phase0.5`, compara oito subconjuntos dos vetos
196/273/1024 e verifica os comparadores anteriores. Ao contrário de
`--skip-source`, `--bypass-veto-sources` deixa a divisão acontecer: desativa só
o veto `elongated_support` das origens indicadas. Reavalia anéis e mantém os
outros vetos, cobertura e ligação. Exige contexto, modo exatamente `local-guard-ribbon`,
IDs inteiros positivos e nenhuma opção `skip-source`. Nunca usar essa ablação
nas baterias de aceitação ou como regra geral.

```powershell
python -m tools.continuity_ablation --node node --wasm $continuityWasm --output outputs/backend-investigation/continuity-ablation-repeat
python -m tools.continuity_context --node node --wasm $continuityWasm --output outputs/backend-investigation/continuity-context-repeat
```

`continuity_context` depende das baterias com nomes fixos `continuity-*` e
observa seam, junção e vaca. Confere SVG/RGBA iguais aos resultados sem contexto.
`support_context` grava até 4096 coordenadas por região, com indicadores de
completude; a geometria independente em Python só é calculada para listas
completas. Razão `null` com `elongated4=true` representa uma reta exata, não
uma região ausente. Ângulos são diagnóstico, não condição dos candidatos.

A ablação preliminar `continuity-ablation` usou um binário anterior, só com
instrumentação. `continuity-ablation-final` foi repetida com o binário final;
todos os SVGs das duas execuções são idênticos.

### Testes atuais

```powershell
$env:CHROMAPATH_TEST_NODE = 'node'
$env:CHROMAPATH_LOCAL_WASM = $continuityWasm
$env:CHROMAPATH_GUARD_WASM = $continuityWasm
$env:CHROMAPATH_OPEN_WASM = $continuityWasm
$env:CHROMAPATH_CONTINUITY_WASM = $continuityWasm
python -m unittest discover -s tests -v
```

**86 testes passaram**, dos quais 21 integrações opcionais. Sem essas variáveis,
65 passam e 21 são explicitamente ignorados. Os testes novos verificam isolamento
do ambiente, ablação exata, fonte de controle nativa, observador sem efeito,
PCA independente, linhas e filtro zero. Não substituem o gate geométrico vermelho.

## Junções e ponta curva — experimento de 16/09

O sexto patch, `visioncortex-0.8.10-junction.patch`, acrescenta `anchor` e
`contact-run`, só na sonda. A ablação em `tools/junction_ablation.py` compara
intervenções efetivas na cadeia 500/739/272/501; nomes de combinações não
garantem que todas as intervenções continuem ocorrendo depois das primeiras.
`contact-run` recupera a diagonal tripla, mas perde parte de uma curva de 192px.

O sétimo patch, `visioncortex-0.8.10-contact-loss.patch`, adiciona **somente**
`--reassign-contact SOURCE PIXEL TARGET` à instrumentação, com contexto e modo
`local-guard-contact`. Altera uma atribuição após a máscara de contato, sem
dispensar cobertura ou ligação. `tools/junction_loss_ablation.py` reproduz os
vetos inteiros e os três destinos de um pixel na curva, além de um contato da
junção. Os IDs existem apenas na fixture diagnóstica.

O oitavo patch, `visioncortex-0.8.10-contact-tip.patch`, acrescenta
`local-guard-contact-tip`. Parte de `contact-run` e devolve ao único destino
protegido adjacente uma parte residual com **um pixel**. É uma hipótese espacial
experimental, sem IDs fixos, tolerância de cor, raio ou ajuste de spline.

Reprodução sem substituir o VTracer instalado:

```powershell
python -m tools.backend_probe.prepare --contact-tip --offline --cache outputs/backend-investigation --root outputs/backend-investigation/NOVA-arvore-fonte
$env:CARGO_TARGET_DIR = (Join-Path (Get-Location) 'outputs/backend-investigation/NOVO-target-tip')
& "$env:CARGO_HOME/bin/cargo.exe" build --manifest-path tools/backend_probe/Cargo.toml --target wasm32-wasip1 --release --offline --locked
$tipWasm = Join-Path $env:CARGO_TARGET_DIR 'wasm32-wasip1/release/chromapath-backend-probe.wasm'
python -m tools.junction_loss_ablation --reassignments --node node --wasm $tipWasm --output outputs/backend-investigation/NOVA-ablation
python -m tools.backend_experiment --contact-tip --node node --wasm $tipWasm --output outputs/backend-investigation/NOVA-geometria
python -m tools.backend_experiment --contact-tip --counterexamples --node node --wasm $tipWasm --output outputs/backend-investigation/NOVOS-contraexemplos
python -m tools.backend_experiment --contact-tip --guard-stress --node node --wasm $tipWasm --output outputs/backend-investigation/NOVO-estresse
python -m tools.backend_regressions --contact-tip --baseline outputs/geometry-baseline-20260908/baseline.json --node node --local-wasm $tipWasm --output outputs/backend-investigation/NOVAS-regressoes
```

O manifesto Cargo atual aponta à árvore original em `outputs`; para compilar
uma árvore reconstruída, ajuste **somente** esse caminho no manifesto de uma
sonda experimental separada. Os comandos de bateria exigem Sharp/Node nas
versões do `tools/package-lock.json`. Na execução registrada, a dependência
estava disponível no runtime da aplicação via `NODE_PATH`; não foi instalada
uma versão nova. Não sobrescrever pastas de resultados existentes.

Relatórios fixados: `junction-tip-{geometry,counterexamples,stress,regressions}`,
`junction-loss-final` e `junction-tip-final-audit-20260916.json`. A fonte
reconstruída em `junction-tip-source-check` é idêntica nos 52 arquivos após
normalizar LF/CRLF. SHA256 do WASM:
`e1dabfb23c2dacc7c9dee7d46fa0508e9f774cb4e246efa7df7a048dcefd958f`.
Os 36 SVGs de produção ficaram idênticos; os seis comparadores anteriores
também. Cobertura raster, ligação e duas ROIs da vaca permaneceram protegidas.
**116 testes passaram** na suíte completa com a build acima.

Gate de 54 casos: `barrier` 10, `ribbon` 6, `support`/`union` 9,
`anchor` 12, `contact-run` 7, `contact-tip` **6**. A curva 192 fase 0,5 foi
recuperada, mas ainda falham arcs-192 fase zero, três seams fase 0,5,
thin-neck-192 fase 0,5 e curved-stroke-384 fase zero. A franja residual é
5,0625/10,0625/20,125px² no SVG das seams. **Nenhum candidato aprovado.**

Para repetir a suíte opcional completa, definir `CHROMAPATH_TEST_NODE` como o
executável Node e `CHROMAPATH_LOCAL_WASM`, `CHROMAPATH_GUARD_WASM`,
`CHROMAPATH_OPEN_WASM`, `CHROMAPATH_CONTINUITY_WASM`, `CHROMAPATH_JUNCTION_WASM`
e `CHROMAPATH_JUNCTION_LOSS_WASM` como `$tipWasm`, então executar
`python -B -m unittest discover -s tests -q`. O gate geométrico continua
independente da suíte. Produção e dependências Python intactas.

## Contornos compartilhados das seams — auditoria de 16/09

Nono patch: `visioncortex-0.8.10-seam-contours.patch`. Aplicação isolada sobre
`--contact-tip` via `prepare.py --seam-contours --offline --cache
outputs/backend-investigation --root NOVA-ARVORE`. Um patch em `outputs` não
altera o VTracer instalado. Para compilar uma árvore reconstruída, usar uma
cópia da sonda cujo `Cargo.toml` aponte para essa árvore; o manifesto existente
continua apontando para a árvore experimental original. A reconstrução
`seam-source-verify` coincidiu em **52/52 arquivos** (finais de linha
normalizados). O WASM usado na auditoria está em
`target-seam-substage/wasm32-wasip1/release/chromapath-backend-probe.wasm`, SHA256
`0e146eb503323e159d137d3192c52bcf258f9a2bb2be6bddd31c7e0817e3d54c`.

`CHROMAPATH_TRACE_MODE=pixel|staircase|polygon|smooth` e a saída spline
normal separam as etapas de contorno; `CHROMAPATH_CONTOUR_GUARD` habilita as
variantes broad/run/hole-run/hole-run-relative; `CHROMAPATH_CURVE_ANCHOR=1`
testa âncora curta no ajuste Bézier. Sem essas variáveis, a sonda produz os
mesmos SVGs/RGBA de `contact-tip` em **66/66** casos confrontados (relatório
`seam-contour-disabled-verify`). A interface Python
`inspect.py` limpa variáveis herdadas e só liga flags explícitas.

Reprodução dos relatórios principais, com Python da `.venv`, Node e Sharp
configurados como na seção anterior (usar sempre novos diretórios de saída):

```powershell
$wasm = 'outputs/backend-investigation/target-seam-substage/wasm32-wasip1/release/chromapath-backend-probe.wasm'
python -m tools.seam_path_audit --node node --wasm $wasm --output outputs/backend-investigation/NOVO-path-audit
python -m tools.seam_contour_candidate --node node --wasm $wasm --guard hole-run-relative --curve-anchor --output outputs/backend-investigation/NOVO-controlled
python -m tools.local_split_acceptance outputs/backend-investigation/NOVO-controlled/report.json --variant contour-guard
python -m tools.seam_contour_candidate --real --node node --wasm $wasm --guard hole-run-relative --curve-anchor --output outputs/backend-investigation/NOVO-real
```

O gate retorna exit 1 porque **ainda há três casos reprovados** de
partição/fusão, apesar de resolver as três seams. A máscara segmentada é
idêntica à de `contact-tip` em 54/54 controlados e 12/12 reais. A regra
ampla foi descartada (38 reprovações e serrilhado no robô). A combinação
restrita ficou em 3/54; 11/12 renders reais idênticos ao `contact-tip`, sete
pixels de antialias distintos na vaca. Os 36 SVGs de produção seguem
idênticos. Os 116 testes Python, 123 unitários e 2 doctests Rust passaram.
Detalhes causais e próximos passos: `docs/experiments.md` e
`docs/next-steps.md`. **Não integrar o patch ainda.**

## Três perdas residuais — sonda de 16/09, ainda reprovada

Décimo patch **isolado**: `visioncortex-0.8.10-residual-audit.patch`, aplicado
depois de `--seam-contours` por `prepare.py --residual-audit --offline --cache
outputs/backend-investigation --root NOVA-ARVORE`. Acrescenta rastreio
`CHROMAPATH_TRACE_SOURCE` sem efeito nas decisões e modo experimental
`local-guard-contact-tip-color`; a ablação `CHROMAPATH_REASSIGN_CONTACT`
também aceita `contact-tip` apenas quando `CHROMAPATH_CONTEXT` está ativo.
O modo de cor compara o pixel original aos **dois destinos já presentes** e
só intervém em par neutro/colorido com vantagem RGB quadrática configurável
(`CHROMAPATH_COLOR_RATIO=2` no ensaio). Nenhum ID, pixel, caso ou caminho
entra na regra. A fonte reconstruída em `residual-source-verify-fixed` é
equivalente nos 52/52 arquivos, normalizando EOL e newline final.

Relatórios: `residual-stage-audit`, `residual-split-ablation`,
`residual-ownership-audit`, `residual-boundary-thin.json`,
`residual-neck-ablation`, `residual-neutral-controlled-verified`,
`residual-neutral-real`, `residual-disabled-final` e
`residual-production-verify`, todos em `outputs/backend-investigation`.
Para repetir em diretórios novos, usar a build experimental em
`target-residual-color/wasm32-wasip1/release/chromapath-backend-probe.wasm`,
Python da `.venv`, Node e `NODE_PATH`/Sharp como acima:

```powershell
python -m tools.seam_contour_candidate --node node --wasm $wasm --guard hole-run-relative --curve-anchor --patch local-guard-contact-tip-color --color-ratio 2 --output outputs/backend-investigation/NOVO-controlled
python -m tools.local_split_acceptance outputs/backend-investigation/NOVO-controlled/report.json --variant contour-guard
python -m tools.seam_contour_candidate --real --node node --wasm $wasm --guard hole-run-relative --curve-anchor --patch local-guard-contact-tip-color --color-ratio 2 --output outputs/backend-investigation/NOVO-real
```

O gate retorna exit 1: **1/54**, `thin-neck-192-phase0.5`. As três seams
continuam corrigidas, mas a regra altera quatro renders reais e piora
medições frente ao candidato anterior. Com flags novas desligadas, 66/66
SVGs/RGBA anteriores foram exatos; 116 testes Python, 123 testes + 2
doctests Rust, build offline e 36 SVGs de produção passaram. **Não promover
para produção.**

## Fit localizado da junção — 17/09, experimental

`prepare.py --neck-fit --offline --cache outputs/backend-investigation --root
NOVA-ARVORE` aplica a cadeia anterior e `visioncortex-0.8.10-neck-fit.patch`.
As fontes novas não substituem automaticamente o caminho do `Cargo.toml`:
compilar apontando o override `patch.crates-io.visioncortex.path` para a nova
árvore, ou usar a árvore experimental já configurada. Produção não é alterada.

`CHROMAPATH_FIT_TRACE=1` registra polígono/quinas, giros/acumulados, cortes,
amostras e controles Bézier antes/depois do recolhimento. No wrapper Python,
usar `fit_trace=True, watch=0`. `fit_variant` aceita `support-join`,
`support-back`, `junction-back`; flags herdadas são removidas. Nenhuma opção
é padrão. `junction-back` é a candidata restrita às quinas côncavas da junção,
não uma correção de cor ou de ownership.

```powershell
$wasm = 'outputs/backend-investigation/target-neck-fit/wasm32-wasip1/release/chromapath-backend-probe.wasm'
python -m tools.neck_fit_audit --node node --wasm $wasm --variants junction-back --output outputs/backend-investigation/NOVO-neck-local
# Somente após aprovação local:
python -m tools.seam_contour_candidate --node node --wasm $wasm --guard hole-run-relative --curve-anchor --fit-variant junction-back --output outputs/backend-investigation/NOVO-neck-full
python -m tools.seam_contour_candidate --real --node node --wasm $wasm --guard hole-run-relative --curve-anchor --fit-variant junction-back --output outputs/backend-investigation/NOVO-neck-real
```

O gate local preservou a ponte e reduziu o máximo do círculo, também em 16×.
Gate completo, sem hipótese cromática: duas reprovações antigas fora do alvo;
52/54 SVGs exatos ao experimento anterior das seams. Há uma pequena piora
de área no outro tamanho de thin-neck e uma curva real alterada no Mickey:
**ainda não promover**. 120 testes Python, 128 Rust +2 doctests, 66 controles
desligados e 36 SVGs de produção passaram. A revisão autoritativa é
`outputs/backend-investigation/neck-fit-final-review/report.json`; a seção
de 17/09 em `docs/experiments.md` contém a cadeia causal e as limitações.

# Próximas etapas do ChromaPath

Este é o ponto de retomada atualizado em 23 de setembro de 2026.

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

**Checkpoint mais recente — eventos + adaptação + validação independente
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

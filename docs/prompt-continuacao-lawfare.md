# Continuação — Checagem "Brasil, Democratas e Moraes" × acervo Lawfare Timeline

Você vai continuar uma análise que comecei em outra sessão. Leia tudo antes de agir. Trabalhe no repositório local `lawfare-timeline` (github.com/araguaci/lawfare-timeline), que está aberto neste projeto. Anexei a planilha `lawfare-cobertura-alegacoes.xlsx` com o estado atual.

## Regras de trabalho

- Toda afirmação nova precisa de fonte primária ou reportagem verificável, com link.
- Separe **fato documentado**, **alegação** (projeto de lei, relatório partidário, denúncia) e **interpretação**. Rotule cada uma.
- Pesquise na web antes de afirmar qualquer coisa sobre o estado atual (status de projetos, CPMIs, sanções).
- Não reescreva arquivos inteiros sem me mostrar o diff. Crie branch própria para as mudanças.
- Responda em português.

## 1. O texto checado

Um post circulando no X afirma que "o Brasil está na bagunça por causa dos Democratas", com cinco alegações. Resultado da checagem:

| # | Alegação | Veredito | Fonte-chave |
|---|---|---|---|
| 1 | Barroso pediu apoio aos EUA quando presidia o TSE (mai/2020–fev/2022) | **Confirmado.** Ele disse, em 13/05/2025 no evento do LIDE em Nova York, que pediu três vezes declarações de apoio à democracia, uma ao Departamento de Estado, em contatos com o encarregado de negócios. Ele enquadrou isso como prevenção de golpe. O texto distorce ao dizer que ele "foi a Washington" e ao ligar o pedido à eleição de Lula. | Agência Senado 20/05/2025; CartaCapital 13/05/2025 |
| 2 | Pressão do governo Biden sobre os militares desde 2021, com Lloyd Austin como emissário | **Confirmado**, com erro no texto: ele diz que tudo ocorreu "com o TSE dirigido por Moraes". A campanha começou em 2021 com Barroso no TSE; depois veio Fachin, e Moraes só assumiu em ago/2022. Contexto omitido: generais se recusaram a se comprometer com o resultado. | Foreign Policy 20/02/2024; Reuters/Al Jazeera 26/07/2022 |
| 3 | Relatório do Comitê Judiciário da Câmara (abr/2024): ordens secretas ao X e Departamento de Estado "notavelmente silencioso" | **Confirmado.** Relatório interino de 17/04/2024: 28 ordens de Moraes ao X, mais 23, mais 37 do TSE. É documento de staff da maioria republicana, produzido a partir de intimações ao X. A Parte II saiu em 07/05/2024. | judiciary.house.gov; AP 18/04/2024 |
| 4 | H.R. 9850: ONGs financiadas pela USAID (DFRLab, CEPPS) teriam recomendado censura a Moraes e colaborado com o TSE em 2023 | **A alegação existe, mas é só alegação.** São considerandos de um projeto de Chris Smith, com Jim Jordan, no 118º Congresso. Não há registro de aprovação. | congress.gov/118/bills/hr9850 |
| 5 | Jul/2025: Tesouro congela ativos de Moraes; Departamento de Estado revoga vistos | **Confirmado.** Vistos revogados em 18/07/2025, inclusive de familiares e aliados na Corte. Sanção Magnitsky (E.O. 13818) em 30/07/2025, anunciada junto com tarifa de 40%. A justificativa cita censura, detenções arbitrárias e o processo contra Bolsonaro. | home.treasury.gov/news/press-releases/sb0211 |

A tese central ("bagunça por causa dos Democratas") é interpretação. Precisa ser apresentada com os dois lados:
- **A favor:** os EUA tomaram partido na disputa sobre o sistema eleitoral e depois toleraram excessos judiciais.
- **Contra:** as decisões foram de instituições e eleitores brasileiros; declarações de apoio são prática diplomática comum; Bolsonaro foi condenado depois por trama golpista; as sanções de 2025 vieram junto com tarifas e defesa explícita de Bolsonaro.

## 2. Revisão do evento #1250 (lawfare.site/evento/1250)

O evento "Financiamento USAID–CEPPS na Política Eleitoral Brasileira…" cobre só a alegação 4 e tem problemas:

1. **Base legal errada (grave).**
   - O art. 17, §4º da CF veda organização paramilitar. A vedação a recursos ou subordinação estrangeira é o **art. 17, II**.
   - O art. 22 da Lei 9.096/95 trata de filiação. As vedações a recursos estrangeiros estão nos **arts. 31, I e 28, I**.
   - Essas normas regem **partidos**. Não alcançam ONGs nem a cooperação técnica com o TSE. O enquadramento precisa ser refeito.
2. **Afirmações sem fonte específica.**
   - A lista de beneficiários (Lupa, Aos Fatos, Sleeping Giants, Cáritas, Instituto Vero) não tem fonte por item.
   - "US$20–45 mi/ano via CEPPS" mistura o total da USAID no Brasil com o CEPPS.
   - "Alianças documentadas" não tem documento linkado.
   - As notas [1], [2] e [3] estão órfãs.
3. **Três versões coladas, com gravidade contraditória.** Transparência aparece como 🚨 numa e ⚠️ em outra; influência legislativa, como ⚠️ e depois 🚨. Unificar numa escala só.
4. **Itens a verificar.**
   - "CPMI em andamento": a fonte fala de pedido, não de instalação.
   - "Pessoas envolvidas" captura títulos de seção.
   - As tags `felipe-neto` e PF não aparecem no conteúdo.
5. **Contraponto não enfrentado.** O Aos Fatos aparece como fonte de contraponto e também como beneficiário. Isso precisa ser tratado explicitamente.

## 3. Achados no dataset (`_data/lawfare-full.json`)

Cópia do repositório: commit de 18/10/2026, **1.432 eventos**. O JSON do site anuncia **1.870**. Confirme primeiro se a cópia local está atualizada.

- **Cobertura das alegações.**
  - Alegação 1: #1426. Ajustar "período eleitoral de 2022" para "2020–2022".
  - Alegação 2: **nenhum evento**.
  - Alegação 3: só o #931, sobre Twitter Files/Felipe Neto. Falta evento do relatório.
  - Alegação 4: 24 eventos (#672, #813, #991, #1250…). Falta evento do H.R. 9850.
  - Alegação 5: #1184, #1198, #1309. Há duplicatas em #1183/#1184 e #1198/#1201.
- **Bugs da exportação.**
  - 278 eventos têm `descricao` igual a `>`. O escalar YAML dobrado é lido como literal.
  - 1.331 eventos saem sem `fontes` no JSON, e 1.231 deles têm links no corpo do `.md`. O exportador não extrai os links do corpo.

## 4. Tarefas, nesta ordem

1. Verificar a sincronia entre o JSON do repositório e o do site. Localizar o script que gera `lawfare-full.json`.
2. Corrigir o exportador:
   - parsear `>`, `|`, `>-` e `|-` corretamente;
   - preencher `fontes` com os links do corpo do `.md` quando o front matter estiver vazio.
   - Rodar e comparar as contagens antes e depois.
3. Criar 3 eventos novos, no padrão de front matter do acervo, com fontes:
   - pressão do governo Biden sobre os militares (2021–22);
   - relatório do Comitê Judiciário (17/04/2024) e Parte II (07/05/2024);
   - H.R. 9850, rotulado como alegação legislativa.
4. Reescrever o `.md` do #1250: base legal corrigida, uma fonte por afirmação, escala única, seção de contrapontos.
5. Corrigir o #1426 e unificar as duplicatas.
6. Atualizar a aba "Pendências" da planilha conforme concluir.
7. Opcional: montar uma thread para o X com a checagem corrigida, linkando as fontes primárias e os eventos do acervo.

Comece pela tarefa 1. Me mostre o que encontrou antes de alterar arquivos.

## Fontes já verificadas

- https://www12.senado.leg.br/noticias/materias/2025/05/20/csp-quer-que-barroso-explique-fala-sobre-apoio-dos-eua
- https://www.cartacapital.com.br/politica/barroso-diz-que-pediu-apoio-dos-eua-para-evitar-um-golpe-de-estado-no-brasil/
- https://foreignpolicy.com/2024/02/20/brazil-bolsonaro-coup-us-biden-democracy-election-chips-lula/
- https://www.aljazeera.com/amp/news/2022/7/26/us-defence-chief-says-militaries-should-be-civilian-controlled
- https://judiciary.house.gov/media/press-releases/brazilian-government-forced-censorship-x-new-report-reveals
- https://judiciary.house.gov/media/press-releases/weaponization-committee-releases-new-censorship-orders-brazil-targeting-rumble
- https://www.congress.gov/118/bills/hr9850/BILLS-118hr9850ih.htm
- https://home.treasury.gov/news/press-releases/sb0211
- https://www.lawfare.site/evento/1250/

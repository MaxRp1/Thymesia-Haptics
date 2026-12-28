# Thymesia Haptics

[English](README.md)

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/) [![Windows](https://img.shields.io/badge/Windows-x64-0078D4)](docs/architecture.md) [![UE](https://img.shields.io/badge/UE-4.27-343434)](docs/architecture.md) [![Testes](https://github.com/MaxRp1/Thymesia-Haptics/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/MaxRp1/Thymesia-Haptics/actions/workflows/test.yml)

Feedback tátil para **Thymesia no PC**, criado para distinguir golpes, deflexões e finalizações no DualShock 4. O projeto começou quando o controle funcionava em outros jogos, mas os impactos de Thymesia quase não eram percebidos.

O construtor Python lê o PAK local e produz três pacotes de substituição. O código acompanha os eventos de combate da Unreal Engine 4.27. Sabre, garra e pena exigem dano confirmado contra um inimigo. Um golpe no ar não deve vibrar.

| Evento | Pesado / leve | Duração |
|---|---|---|
| Sabre | 35% / 65% | 100 ms |
| Garra | 65% / 55% | 150 ms |
| Garra com roubo | 90% / 80% | 230 ms |
| Pena à distância | 35% / 60% | 110 ms |
| Parry | 40% / 100% | 85 ms |
| Dano recebido A, B, C | 85% / 75% | 220 ms |

O preparo acompanha a apresentação da finalização. O dano dispara o impacto e a atualização do personagem agenda o eco sem bloquear o jogo. O perfil comum usa 100 ms de preparo, impacto de 300 ms, intervalo de 60 ms e eco de 200 ms. O perfil de chefe usa 140, 400, 75 e 280 ms, respectivamente. **A rota de chefe só foi simulada.**

## Instalação pela interface gráfica

Com o jogo fechado, abra **Haptics.cmd** na raiz do projeto ou execute `python haptics_gui.py`. O instalador local em português requer Python 3.11+ e o compilador C# x64 do .NET Framework 4.x no Windows. Confira a pasta detectada, ajuste os efeitos e clique em **Instalar Haptics**. Guarde a opção anterior da Steam e copie o comando mostrado na interface.

Veja o [guia de instalação e restauração](GUI.md). Escolha apenas um método. A GUI usa uma pasta de iniciador própria e restaura o estado anterior, inclusive os pacotes que já existiam.

## Instalação manual

Use Windows x64, edição Steam compatível, Python 3.11+ sem `-O` e o compilador C# x64 do .NET Framework 4.x para o iniciador. Não são necessários pacotes Python adicionais. O ambiente observado usou DualShock 4, Bluetooth e Steam Input. A DLL SDL2 vem com o jogo.

1. Feche o jogo. No PowerShell, na raiz do projeto, execute `python build.py --reference`. Se necessário, acrescente `--game "<pasta do jogo>"` ou defina `THYMESIA_DIR` para a pasta que contém `PlagueProject`.
2. Execute `.\launcher\build.ps1`. Guarde os pacotes anteriores e as opções de inicialização fora da pasta do jogo. Resolva conflitos com mods que substituem os mesmos Blueprints.
3. Copie os três arquivos abaixo de `build/` para `PlagueProject/Content/Paks/`.

- `Thymesia_Contatos_998_P.pak`
- `Thymesia_Execucoes_997_P.pak`
- `Thymesia_Haptics_999_P.pak`

4. Crie `Thymesia-Haptics` ao lado de `PlagueProject.exe`. Copie `build/Sessao.exe` para ela. Nas opções de inicialização deste jogo na Steam, use `"<pasta do jogo>\Thymesia-Haptics\Sessao.exe" %command%` com o caminho real. O iniciador ajusta a variável SDL apenas no processo filho. O gerador não altera o Steam Input.
5. Inicie pela Steam com a vibração habilitada. Compare um ataque no ar, um acerto, uma pena à distância e um parry. A versão pública do iniciador foi recompilada e validada sem iniciar uma partida. A campanha usou o iniciador anterior.

## Configurar e remover

Edite `config/combat.json` e `config/finishers.json`. Cada tripla representa motor pesado e leve entre 0 e 1 e duração em ms. Acrescente `"pena"` ou `"chefe.eco"` a `desativados` no segundo arquivo para silenciar esses eventos. Recompile com `python build.py` sem `--reference` e troque os três pacotes com o jogo fechado.

Para remover, retire só os três arquivos listados, restaure as opções anteriores da Steam e retire sua cópia do iniciador. Preserve outros mods e pacotes originais.

## Limitações e diagnóstico

Se faltar vibração, confira carga, conexão, Steam Input, vibração no jogo e caminho do iniciador. Se L1 lançar uma pena, confira o perfil individual do jogo. L1 deve enviar LB e L2 deve enviar LT. Erros de integridade indicam uma edição ou um arquivo inesperado. Pare e revise a compatibilidade. Alguns ataques longos compartilham o marcador da garra normal. O tempo do eco depende dos quadros. USB e outros controles não foram validados separadamente nesta revisão.

## Testes e colaboração

Execute `python -m unittest discover -s tests -v` na raiz. A suíte sintética também roda no fluxo de CI definido no repositório. O teste de integração usa arquivos locais e `--reference`. O autor relata cerca de 20 horas de campanha com os dois mods e todas as conquistas. Esse relato não certifica todas as combinações de hardware ou versões do jogo.

Leia [a arquitetura](docs/architecture.md), [o guia de contribuição](CONTRIBUTING.md), [o histórico](CHANGELOG.md) e [o escopo de distribuição](docs/rights.md). Use exemplos inventados em testes e relatos públicos.

## Créditos

Projeto independente do mantenedor, com assistência do OpenAI Codex na análise, programação, revisão e documentação. O mantenedor dirigiu o trabalho e testou o jogo. Thymesia é um jogo da OverBorder Studio, publicado pela Team17. Este projeto não é oficial nem endossado pelos titulares. O código próprio segue a [licença MIT](LICENSE).

# Thymesia Haptics • Instalador local experimental

Extraia o conteúdo do ZIP diretamente na raiz da cópia de Thymesia-Haptics, ao lado de build.py. Não extraia na Steam. Esta extensão precisa do código do repositório. Não inclui o jogo, pacotes, launcher compilado ou a tradução.

## Como usar

1. Feche Thymesia. No Windows x64, abra Haptics.cmd com Python 3.11 ou mais recente e o compilador x64 do .NET Framework 4.x já instalados. Se necessário, use `python haptics_gui.py` no PowerShell. Não execute como administrador.
2. Mantenha o terminal aberto. A interface abre no navegador padrão, usando 127.0.0.1 e uma porta temporária. Se não abrir, copie o endereço do terminal para o Edge ou Chrome. Nenhum serviço externo é necessário.
3. Confira a pasta detectada. Para outra instalação, selecione a pasta que contém PlagueProject.exe ou cole o caminho absoluto e clique em Verificar. Se o seletor não funcionar, confira a instalação de tkinter ou use o campo de texto.
4. Escolha um evento na lista rolável. Ajuste os motores e a duração. O intervalo é compartilhado entre as três fases de cada tipo de execução. O teste envia apenas o pulso selecionado ao primeiro controle com vibração exposta ao navegador. Pressione um botão com a aba ativa. Tente USB se Bluetooth não responder. Esse teste não comprova a resposta do jogo via Steam Input.
5. Salve uma cópia do comando atual de inicialização da Steam. Clique em Instalar Haptics e confirme. A geração ocorre em pasta temporária com o build.py do repositório e compilação de launcher/Sessao.cs. O perfil só é salvo após sucesso. O botão de padrão usa os JSON atuais de config/. Não edita esses arquivos.
6. Em Steam → Thymesia → Propriedades → Geral, use a linha da interface no lugar da anterior. Não junte dois lançadores. Preserve seu Steam Input. Teste um golpe no ar, um acerto, a pena, um parry e uma execução. O launcher compilado e o perfil de chefe precisam de confirmação em hardware.
7. Feche o terminal após concluir. Para ajustar, reabra com o jogo fechado. Aplicar alterações mantém a primeira cópia de segurança.

## Reversão e limites

Apenas os três pacotes Contatos, Execucoes e Haptics e Haptics-GUI/Sessao.exe são gerenciados. A tradução e o iniciador antigo ficam intactos. A GUI guarda estado e backup em %LOCALAPPDATA%/ThymesiaHapticsGUI, por caminho da instalação e usuário do Windows. Não apague a pasta nem mova o jogo antes de restaurar.

Desfazer instalação repõe o estado anterior, inclusive os PAKs antigos se já existiam. Reponha manualmente o comando anterior na Steam ou deixe vazio se estava vazio. A GUI bloqueia alterações se os arquivos gerenciados divergirem. Se a gravação falhar, tenta desfazer a operação. Não interrompa o terminal durante a escrita. Em caso de queda de energia ou arquivo busy residual, preserve os backups e confira o estado dos arquivos antes de tentar novamente.

Execute `python -m unittest discover -s tests -v` na raiz. Os testes da GUI usam arquivos sintéticos e não iniciam o jogo. Esta versão precisa de validação em Windows antes de uma release.

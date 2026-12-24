# Controle digital com ESP32

**UNIVASF — Sistemas de Controle II — 2026.2**  
Grupo 9 — André Vitor Coelho Torres e Hélen Albuquerque Bastos  
Professor Juracy Emanuel Magalhães da Franca

[Relatório técnico em PDF](Relatorio-G9.pdf)

## Demonstração

A [apresentação final do Grupo 9](https://drive.google.com/file/d/1laSbGnR-AVUEqBKQj52oE9XM5cQy1hej/view) reúne o projeto e a simulação, a execução com o ESP32 real e a análise dos gráficos. O vídeo tem aproximadamente 9 min 28 s. Uma cópia compacta em 720p está hospedada no Google Drive.

## Projeto

A planta Gp(s) = 1/[s(s+6)(s+10)] é simulada em Python com retentor de ordem zero e período nominal de 10 ms. Para o par desejado com ζ = 0,456 e ωn = 7,98 rad/s, o lugar das raízes discreto fornece a seguinte lei de controle.

    u[k] = 0,701318 u[k−1] + 2112,4691 e[k] − 1989,4485 e[k−1]

No ensaio HIL, o PC envia o erro e[k] ao ESP32. A placa executa a lei de controle e retorna u[k] e o intervalo em microssegundos. O computador atualiza a planta com u[k] + d[k].

## Reprodução

A partir da raiz do repositório, com Python 3.13 e um ambiente virtual ativo, execute um comando por vez. Feche os gráficos para avançar. Os scripts gravam as saídas no diretório de execução. As séries utilizadas no relatório ficam preservadas em dados/.

    python -m pip install -r requirements.txt
    python python/01_projeto_controlador.py
    python python/02_resposta_ideal.py

O primeiro script calcula o controlador e produz os gráficos de estabilidade e resposta ao degrau. O segundo gera referencia_ideal.csv e o gráfico da saída com a ação de controle. Ambos funcionam sem a placa.

### Ensaio HIL com a placa

1. Abra firmware/G9/G9.ino na IDE Arduino com o suporte Arduino-ESP32 3.x. Selecione a placa ESP WROOM 32 e a porta correspondente e grave o programa.
2. Feche o monitor serial. Ajuste PORTA no terceiro script conforme a conexão USB (COM4 na configuração fornecida). Use o mesmo diretório de execução do segundo script.
3. Execute o comando abaixo com a placa conectada.

    python python/03_hil_serial.py

A conexão opera a 115200 bit/s. O comando R reinicia os estados e a placa confirma com OK. Depois das 300 primeiras amostras, use a janela do gráfico em foco. A tecla s alterna a referência entre 1 e 0,5. A tecla p alterna a perturbação entre 0 e 50. Aguarde a estabilização entre mudanças. A tecla q encerra o ensaio e grava os CSVs e as figuras. Para analisar os intervalos medidos, consulte periodo_us em hil_tempo_real_g9.csv a partir da segunda amostra. O tempo kTs no gráfico é nominal.

## Dados e figuras do relatório

- Figura 1 — arquitetura HIL do Grupo 9, com a planta no computador e o controlador no ESP32.
- Figuras 2 e 3 — projeto do controlador e análise da malha no script 01.
- Figura 4 e Tabela 1 — [referência ideal](dados/referencia_ideal.csv) e [ensaio do degrau](dados/dados_hil_g9.csv).
- Figura 5 — ensaio com mudança de referência e perturbação, reproduzível com `python/03_hil_serial.py` e `firmware/G9/G9.ino`.


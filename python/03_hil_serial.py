import threading
import time
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import control as ct
import serial

PORTA, BAUD, Ts = 'COM4', 115200, 0.01
D_PERT = 50.0        # degrau de perturbacao somado a u[k]
JANELA = 600         # amostras visiveis (6 s)
N_DEGRAU = 300       # amostras do ensaio comparado com a referencia ideal

Gz = ct.c2d(ct.tf([1], [1, 16, 60, 0]), Ts, method='zoh')
b = np.asarray(Gz.num[0][0])
a = np.asarray(Gz.den[0][0])[1:]

estado = {'r': 1.0, 'd': 0.0, 'rodando': True, 'erro': None}
dados = []           # (t, r, y, u, d, periodo_us)

def conectar():
    ser = serial.Serial(PORTA, BAUD, timeout=0.2)
    time.sleep(2.0)
    ser.reset_input_buffer()
    ser.write(b"R\n")
    limite = time.time() + 5
    while ser.readline().decode(errors='ignore').strip() != "OK":
        if time.time() > limite:
            ser.close()
            raise RuntimeError("ESP32 nao respondeu 'OK'. Confira porta e firmware.")
    return ser

def malha(ser):
    y_h, v_h = np.zeros(3), np.zeros(3)   # v = entrada da planta (u + d)
    k = 0
    try:
        while estado['rodando']:
            r, d = estado['r'], estado['d']
            y = float(-a @ y_h + b @ v_h)
            ser.write(f"{r - y:.6f}\n".encode())
            campos = ser.readline().decode(errors='ignore').strip().split(',')
            if len(campos) != 2:
                raise RuntimeError(f"Resposta invalida na amostra {k}: {campos}")
            u, periodo = float(campos[0]), int(campos[1])
            dados.append((k * Ts, r, y, u, d, periodo))
            y_h = np.r_[y, y_h[:2]]
            v_h = np.r_[u + d, v_h[:2]]
            k += 1
    except Exception as exc:
        estado['erro'] = exc
        estado['rodando'] = False

def tecla(ev):
    if ev.key in ('s', 'p') and len(dados) < N_DEGRAU:
        return                      # nao perturba o ensaio ao degrau
    if ev.key == 's':
        estado['r'] = 0.5 if estado['r'] == 1.0 else 1.0
    elif ev.key == 'p':
        estado['d'] = D_PERT if estado['d'] == 0.0 else 0.0
    elif ev.key == 'q':
        plt.close('all')

def salvar_figuras(M):
    t, r, y, u, d, per = M.T
    fig, eixos = plt.subplots(3, 1, sharex=True, figsize=(9, 8))
    for ax, sinais, nome in zip(eixos, ([(r, 'r[k]'), (y, 'y[k]')], [(u, 'u[k]')], [(d, 'd[k]')]),
                                ('Saída', 'Controle', 'Perturbação')):
        for v, rot in sinais:
            ax.step(t, v, where='post', label=rot)
        ax.set_ylabel(nome)
        ax.grid(True)
        ax.legend(loc='upper right')
    eixos[0].set_title('Ensaio HIL em tempo real (ESP32)')
    eixos[2].set_xlabel('Tempo (s)')
    fig.tight_layout()
    fig.savefig('07_tempo_real.png', dpi=200)

    if len(M) < N_DEGRAU:
        print("Ensaio menor que 3 s: comparacao com a referencia nao gerada.")
        return
    n = N_DEGRAU
    np.savetxt('dados_hil_g9.csv', M[:n, :4], delimiter=',',
               header='t_s,r,y_hil,u_hil', comments='')
    ideal = np.loadtxt('referencia_ideal.csv', delimiter=',', skiprows=1)
    erro = y[:n] - ideal[:, 1]
    fig, eixos = plt.subplots(3, 1, sharex=True, figsize=(9, 8))
    eixos[0].step(t[:n], ideal[:, 1], 'k--', where='post', label='Ideal')
    eixos[0].step(t[:n], y[:n], where='post', label='HIL (ESP32)')
    eixos[1].step(t[:n], ideal[:, 2], 'k--', where='post', label='u ideal')
    eixos[1].step(t[:n], u[:n], where='post', label='u HIL')
    eixos[2].step(t[:n], erro, where='post', label='y HIL - y ideal')
    for ax, nome in zip(eixos, ('Saída y[k]', 'Controle u[k]', 'Erro')):
        ax.set_ylabel(nome)
        ax.grid(True)
        ax.legend(loc='best')
    eixos[0].set_title('Comparação: HIL x resposta ideal')
    eixos[2].set_xlabel('Tempo (s)')
    fig.tight_layout()
    fig.savefig('06_comparacao_hil_vs_ideal.png', dpi=200)
    ya = y[:n]
    fora = np.where(np.abs(ya - 1) > 0.02)[0]
    print(f"Degrau: Mp {100 * (ya.max() - 1):.2f}% | Tp {t[ya.argmax()]:.2f} s | "
          f"Ta(2%) {(fora.max() + 1) * Ts:.2f} s | diferenca max {np.abs(erro).max():.2e}")

def main():
    ser = conectar()
    for nome in ('keymap.save', 'keymap.pan'):   # libera as teclas s e p
        plt.rcParams[nome] = []
    fig, (ax1, ax2) = plt.subplots(2, 1, sharex=True, figsize=(9, 7))
    l_r, = ax1.plot([], [], 'k--', label='r[k]')
    l_y, = ax1.plot([], [], label='y[k]')
    l_u, = ax2.plot([], [], color='tab:orange', label='u[k]')
    ax1.set_ylabel('Saída')
    ax2.set_ylabel('Controle')
    ax2.set_xlabel('Tempo (s)')
    for ax in (ax1, ax2):
        ax.grid(True)
        ax.legend(loc='upper right')
    fig.canvas.mpl_connect('key_press_event', tecla)

    def atualizar(_):
        bloco = dados[-JANELA:]
        if not bloco:
            return
        t, r, y, u, d, per = np.array(bloco).T
        l_r.set_data(t, r)
        l_y.set_data(t, y)
        l_u.set_data(t, u)
        for ax in (ax1, ax2):
            ax.relim()
            ax.autoscale_view()
        ax1.set_title(f"s: setpoint | p: perturbação ({'LIGADA' if d[-1] else 'desligada'}) | "
                      f"q: sair | período médio {per.mean() / 1000:.2f} ms")

    fio = threading.Thread(target=malha, args=(ser,), daemon=True)
    fio.start()
    anim = FuncAnimation(fig, atualizar, interval=100, cache_frame_data=False)
    plt.show()
    estado['rodando'] = False
    fio.join(timeout=1)
    ser.close()

    if estado['erro']:
        print("Ensaio interrompido:", estado['erro'])
    if dados:
        M = np.array(dados)
        np.savetxt('hil_tempo_real_g9.csv', M, delimiter=',',
                   header='t_s,r,y,u,d,periodo_us', comments='')
        salvar_figuras(M)
        p = M[1:, 5] if len(M) > 1 else M[:, 5]
        print(f"{len(M)} amostras | periodo (us): media {p.mean():.0f}, "
              f"min {p.min():.0f}, max {p.max():.0f}")

if __name__ == '__main__':
    main()
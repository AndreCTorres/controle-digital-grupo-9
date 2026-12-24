import numpy as np
import matplotlib.pyplot as plt
import control as ct

# 1. DEFINIÇÃO E DISCRETIZAÇÃO DA PLANTA (ZOH)

Ts = 0.01  # Período de amostragem (s)

num_s = [1.0]
den_s = np.convolve([1, 0], np.convolve([1, 6], [1, 10]))
Gp_s = ct.tf(num_s, den_s)

Gp_z = ct.c2d(Gp_s, Ts, method='zoh')
print("=== PLANTA CONTÍNUA Gp(s) ===")
print(Gp_s)
print(f"\n=== PLANTA DISCRETA Gp(z) [ZOH, Ts = {Ts} s] ===")
print(Gp_z)

# 2. REQUISITOS E POLOS DESEJADOS NO PLANO z

zeta = 0.456
wn = 7.98
sigma = zeta * wn
wd = wn * np.sqrt(1 - zeta**2)

s_d = -sigma + 1j * wd
z_d = np.exp(s_d * Ts)

print(f"\nPolos desejados no plano s: {sigma*-1:.4f} +/- j{wd:.4f}")
print(f"Polos desejados no plano z: {z_d.real:.6f} +/- j{z_d.imag:.6f}")
print(f"|z_d| = {abs(z_d):.6f} | Ângulo = {np.degrees(np.angle(z_d)):.4f}°")

# 3. PROJETO DO CONTROLADOR D(z) POR AVANÇO DE FASE

# Avalia Gp(z_d)
Gp_val = ct.evalfr(Gp_z, z_d)
angle_Gp = np.degrees(np.angle(Gp_val))

# Zero cancelando o polo lento em z = exp(-6*Ts)
z0 = np.exp(-6 * Ts)
ang_z0 = np.degrees(np.angle(z_d - z0))

# Condição de fase: angle_Gp + ang_z0 - ang_p0 = -180°
ang_p0 = (angle_Gp + ang_z0 + 180) % 360
if ang_p0 > 180:
    ang_p0 -= 360

# Posição real do polo p0
p0 = z_d.real - z_d.imag / np.tan(np.radians(ang_p0))

# Controlador sem ganho para calcular Kc pela condição de módulo
D_base = ct.tf([1, -z0], [1, -p0], Ts)
L_val = ct.evalfr(D_base * Gp_z, z_d)
Kc = 1.0 / abs(L_val)

# Controlador final D(z) = (b0 + b1*z^-1) / (1 + a1*z^-1)
D_z = Kc * D_base
b0 = Kc
b1 = -Kc * z0
a1 = -p0

print("\n=== CONTROLADOR DIGITAL D(z) PROJETADO ===")
print(D_z)
print(f"Zero z0 = {z0:.6f} | Polo p0 = {p0:.6f} | Ganho Kc = {Kc:.6f}")
print("\n=== EQUAÇÃO A DIFERENÇAS FINAL (para o ESP32) ===")
print(f"u[k] = {-a1:.6f} * u[k-1] + {b0:.6f} * e[k] + ({b1:.6f}) * e[k-1]")

# 4. MALHA FECHADA E MÉTRICAS DE DESEMPENHO (ETAPA 2)

L_z = D_z * Gp_z
T_z = ct.feedback(L_z, 1)

print("\n=== POLOS DE MALHA FECHADA ===")
for p in ct.poles(T_z):
    print(f"  {p:.6f}  (|p| = {abs(p):.6f})")

t_sim = np.arange(0, 3.0, Ts)
t, y = ct.step_response(T_z, T=t_sim)
info = ct.step_info(T_z, T=t_sim, SettlingTimeThreshold=0.02)

print("\n=== MÉTRICAS DA RESPOSTA AO DEGRAU (IDEAL) ===")
print(f"  Sobressinal (Overshoot): {info['Overshoot']:.2f}%")
print(f"  Tempo de Pico (Tp):      {info['PeakTime']:.4f} s")
print(f"  Tempo de Subida (10-90%):{info['RiseTime']:.4f} s")
print(f"  Tempo de Acomodação (2%):{info['SettlingTime']:.4f} s")
print(f"  Erro em regime:          {abs(1.0 - y[-1]):.6f}")

# 5. GRÁFICOS DE ANÁLISE

# Gráfico 1: Lugar das Raízes Discreto
plt.figure(figsize=(7, 6))
ct.rlocus(L_z, grid=True, title='')
plt.plot([z_d.real, z_d.real], [z_d.imag, -z_d.imag],
         'gD', markersize=13, label='Polos desejados $z_d$')
plt.title('Lugar das Raízes de $D(z)G_p(z)$ ($T_s = 0,01$ s)')
plt.xlabel('Parte Real')
plt.ylabel('Parte Imaginária')
plt.xlim([0.2, 1.15])
plt.ylim([-0.5, 0.5])
plt.legend()
plt.tight_layout()
plt.savefig('01_lugar_raizes.png', dpi=300)

# Gráfico 2: Mapa de Polos e Zeros de Malha Fechada
plt.figure(figsize=(6, 6))
ct.pzmap(T_z, plot=True, grid=True, title='Mapa de Polos e Zeros - Malha Fechada $T(z)$')
plt.tight_layout()
plt.savefig('02_mapa_pz.png', dpi=300)

# Gráfico 3: Resposta em Frequência (Bode) de Malha Aberta
plt.figure(figsize=(8, 6))
ct.bode_plot(L_z, dB=True, deg=True, margins=True)
plt.suptitle('Diagrama de Bode de Malha Aberta $D(z)G_p(z)$')
plt.tight_layout()
plt.savefig('03_bode.png', dpi=300)

# Gráfico 4: Resposta ao Degrau em Malha Fechada
plt.figure(figsize=(8, 4.5))
plt.step(t, y, where='post', linewidth=1.8, label='Saída $y[k]$')
plt.axhline(1.0, color='k', linestyle='--', alpha=0.6, label='Referência $r[k]$')
plt.axhline(1.02, color='r', linestyle=':', alpha=0.5, label='Faixa $\pm 2\%$')
plt.axhline(0.98, color='r', linestyle=':', alpha=0.5)
plt.title('Resposta ao Degrau em Malha Fechada (Referência Ideal)')
plt.xlabel('Tempo (s)')
plt.ylabel('Amplitude')
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.savefig('04_resposta_degrau.png', dpi=300)

plt.show()
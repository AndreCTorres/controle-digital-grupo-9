import numpy as np
import matplotlib.pyplot as plt
import control as ct

# ==============================================================================
# 1. DEFINIÇÃO DO SISTEMA DISCRETO (T_s = 0.01 s)

Ts = 0.01

# Planta contínua: Gp(s) = 1 / [s(s+6)(s+10)]
num_s = [1.0]
den_s = np.convolve([1, 0], np.convolve([1, 6], [1, 10]))
Gp_s = ct.tf(num_s, den_s)

# Discretização ZOH
Gp_z = ct.c2d(Gp_s, Ts, method='zoh')

# Controlador projetado na Etapa 1: D(z) = Kc * (z - z0) / (z - p0)
z0 = 0.941765
p0 = 0.701318
Kc = 2112.4691
D_z = ct.tf([Kc, -Kc * z0], [1.0, -p0], Ts)

# Malha fechada (saída y[k] / referência r[k])
T_z = ct.feedback(D_z * Gp_z, 1)

# Esforço de controle (sinal u[k] / referência r[k])
S_u = ct.feedback(D_z, Gp_z)

# ==============================================================================
# 2. SIMULAÇÃO DA RESPOSTA AO DEGRAU UNITÁRIO (REFERÊNCIA IDEAL)

t_sim = np.arange(0, 3.0, Ts)
t, y = ct.step_response(T_z, T=t_sim)
_, u = ct.step_response(S_u, T=t_sim)

# ==============================================================================
# 3. EXTRAÇÃO AUTOMÁTICA DAS MÉTRICAS DE DESEMPENHO

info = ct.step_info(T_z, T=t_sim, SettlingTimeThreshold=0.02)
erro_regime = abs(1.0 - y[-1])

print("=== MÉTRICAS DE DESEMPENHO - RESPOSTA IDEAL (MALHA FECHADA) ===")
print(f"  Sobressinal percentual (Mp): {info['Overshoot']:.2f}%")
print(f"  Tempo de pico (Tp):          {info['PeakTime']:.3f} s")
print(f"  Tempo de subida (10% a 90%): {info['RiseTime']:.3f} s")
print(f"  Tempo de acomodação (±2%):   {info['SettlingTime']:.3f} s")
print(f"  Valor final y[k]:            {y[-1]:.6f}")
print(f"  Erro em regime permanente:   {erro_regime:.6f}")
print(f"  Esforço inicial u[0]:        {u[0]:.2f}")
print(f"  Esforço máximo |u[k]|:       {np.max(np.abs(u)):.2f}")

# Salva os dados para comparação futura com o ESP32 (Etapa 3)
dados = np.column_stack((t, y, u))
np.savetxt('referencia_ideal.csv', dados, delimiter=',',
           header='t_s,y_ideal,u_ideal', comments='')
print("\nArquivo 'referencia_ideal.csv' salvo com sucesso.")

# ==============================================================================
# 4. GRÁFICOS DA RESPOSTA IDEAL E DO ESFORÇO DE CONTROLE

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.5, 6.5), sharex=True)

# Saída y[k]
ax1.step(t, y, where='post', linewidth=1.8, color='#1f77b4', label='Saída ideal $y[k]$')
ax1.axhline(1.0, color='k', linestyle='--', alpha=0.6, label='Referência $r[k]$')
ax1.axhline(1.02, color='r', linestyle=':', alpha=0.6, label='Faixa $\\pm 2\\%$ ($0,98$ a $1,02$)')
ax1.axhline(0.98, color='r', linestyle=':', alpha=0.6)
ax1.plot(info['PeakTime'], info['Peak'], 'ro', markersize=6,
         label=f"Pico: {info['Peak']:.3f} em $T_p = {info['PeakTime']:.3f}$ s")
ax1.set_title('Resposta Temporal Simulada em Malha Fechada (Referência Ideal)')
ax1.set_ylabel('Saída $y[k]$')
ax1.grid(True, alpha=0.4)
ax1.legend(loc='lower right', fontsize=9)

# Sinal de controle u[k]
ax2.step(t, u, where='post', linewidth=1.5, color='#ff7f0e', label='Sinal de controle $u[k]$')
ax2.axhline(0, color='k', linewidth=0.7, alpha=0.5)
ax2.set_xlabel('Tempo (s)')
ax2.set_ylabel('Atuação $u[k]$')
ax2.grid(True, alpha=0.4)
ax2.legend(loc='upper right', fontsize=9)

plt.tight_layout()
plt.savefig('05_referencia_ideal.png', dpi=300)
plt.show()
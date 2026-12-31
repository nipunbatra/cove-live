import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import numpy as np
x = np.linspace(0, 12, 400)
fig, ax = plt.subplots(figsize=(8, 4), layout="constrained")
for decay, color in zip([0.06, 0.18, 0.4], ["#0256aa", "#088571", "#e15732"]):
    ax.plot(x, np.cos(2*x)*np.exp(-decay*x), label=f"decay {decay}", linewidth=2.5, color=color)
ax.set(xlabel="Time (s)", ylabel="Amplitude", title="Damped oscillations")
ax.spines[["top", "right"]].set_visible(False)
ax.legend(frameon=False)
plt.show()

"""Change latitude, save, and run again to compare daylight."""
import numpy as np
import matplotlib.pyplot as plt

latitude = 23.2
days = np.arange(1, 366)
tilt = -23.44 * np.cos(2 * np.pi * (days + 10) / 365)

fig, ax = plt.subplots(figsize=(8, 4), layout="constrained")
for lat, color in [(latitude, "#0879d7"), (0, "#899794"), (-latitude, "#de6530")]:
    angle = -np.tan(np.radians(lat)) * np.tan(np.radians(tilt))
    hours = 24 / np.pi * np.arccos(np.clip(angle, -1, 1))
    ax.plot(days, hours, lw=2.5, label=f"{lat:g}°", color=color)
    print(f"{lat:6.1f}°   {hours.min():.1f} to {hours.max():.1f} hours")

ax.set(title="Daylight through the year", ylabel="Hours of daylight")
ax.set_xticks([1, 60, 121, 182, 244, 305], ["Jan", "Mar", "May", "Jul", "Sep", "Nov"])
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="y", alpha=0.2)
ax.legend(ncol=3, frameon=False)
plt.show()

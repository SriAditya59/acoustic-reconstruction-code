# ============================================================
# Cell 5 (optional): Plot forcing signal (if useful)
# ============================================================

forcing_path = Path("../data_forcing/wave_forcing600 1.csv")  # adjust if needed
if forcing_path.exists():
    data_forcing = pd.read_csv(forcing_path)
    t_forcing = data_forcing["t"].values
    f_forcing = data_forcing["f"].values

    # Here your test uses T_total = 25, but forcing may be longer
    mask = t_forcing <= t_num[-1]
    t_forcing_vis = t_forcing[mask]
    f_forcing_vis = f_forcing[mask]

    plt.figure(figsize=(6, 3))
    plt.plot(t_forcing_vis, f_forcing_vis, linewidth=1.0)
    plt.title("Broadband forcing applied at the inlet")
    plt.xlabel("t [-]")
    plt.ylabel("f [-]")
    plt.grid(True)
    plt.xlim(t_forcing_vis[0], t_forcing_vis[-1])
    plt.tight_layout()
    plt.show()
else:
    print("Forcing file not found at", forcing_path)

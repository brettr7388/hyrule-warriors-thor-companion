# Install: Hyrule Warriors Companion (Eden Duo, AYN Thor)

1. Install Eden Duo with dual-screen runtime 18 or newer.
2. Live values need *Hyrule Warriors: Definitive Edition* with update **1.0.1** installed in Eden (build `815A2C19D1767896`). On the base game, 1.0.0 (build `0C869F41B8B9175E`), the bottom screen shows **UPDATE GAME TO 1.0.1**. To add the update, install it the same way as this mod: long-press the game, open **Add-ons**, tap **Install**, and pick the update file.
3. Copy `dist/0100AE00096EA000-HyruleWarriorsDS-1.0.1.dsmod.zip` (or the same file from the GitHub release) to the Thor; do not rename or unzip it.
4. In Eden Duo, long-press the game, open **Add-ons**, tap **Install**.
5. In **Content type** pick **Dual screen mods**, tap **OK**, select the zip (it then shows in the Add-ons list).
6. Launch the game and start a battle. The bottom screen shows a parchment HUD: ten hearts (a visual fraction of HP, in half-heart steps), a large KO count, a magic bar, three special stocks, rupees, and a match timer once the clock unit is confirmed. Before a battle you will see **WAITING FOR GAME**.
7. First run, glance-check that hearts, KOs, magic, special stocks and rupees match the game. The timer stays hidden until the companion sees a seconds or 60 fps clock. When special fills, the stock tray pulses gold (always on; Eden Duo has no package sound API). There is no settings page.
8. If the screen stays on **WAITING FOR GAME** during a battle, read the small line under it. It names the game version and which reads work (`ok`), did not resolve (`no`), or came back out of range (`bad`). **COMPANION OFFLINE** means Eden refused to start the module, and the line under it is Eden's own reason.
9. Installing a newer version replaces this one; remove it from the same Add-ons list.

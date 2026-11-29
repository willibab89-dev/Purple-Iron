# Download and play on Windows

1. Sign in to GitHub and open this repository's **Actions** tab.
2. Open the successful run for the desired commit on branch **unique-species**. Under **Artifacts**, click **kantwo-199-species-bps** to download the ZIP, then extract it.
3. Obtain Floating IPS (Flips) from its official project: https://github.com/Alcaro/Flips/releases
4. Open Flips and select **Apply Patch**. Choose `pokered-custom-fronts.bps` or `pokeblue-custom-fronts.bps`, then select your matching original ROM. Save the result under a new filename.
5. Open the patched ROM in your Game Boy emulator.

See `PLAYER-OVERVIEW.md` for a short introduction and `EARLY-SPECIES-ABILITIES.md` for the expanded ability pools and behavior. See `HEALING-ITEM-PRICES.md` for revised medicine and vending prices. This build adds curated visible-item loot, Ability/Nature Capsules and First Aid. See `CURATED-LOOT-AND-SUPPLIES.md` for pools, item effects and the postgame vendor. Saves from the preceding 183-species build remain compatible; collected items stay collected.

**Earlier 151/172/176-species saves require a fresh start.** Saves from the preceding 183-species build remain compatible with this type update. See `SEVEN-MORE-SPECIES.md` for locations and `MEOWTH-PSYDUCK-MANKEY.md` for the latest changes (`PARAS-VENONAT-DIGLETT.md` covers the previous review) (`PUFF-BATS-AND-FLOWERS.md` covers the previous review) (`CLEFAIRY-AND-VULPIX.md` covers the preceding review) (`SANDSHREW-AND-NIDOS.md` covers the previous patch) (`RATTATA-FEAROW-RAICHU.md` covers the previous review) (`EARLY-BUGS-AND-BIRDS.md` covers the preceding patch); `STARTER-REDESIGNS.md` and `SPECIES-TUNING-1.md` cover the earlier reviews.

Use the unmodified English USA/Europe Red or Blue release. Japanese, translated, already patched and other modified ROMs are incompatible. Keep your original ROM and save file backed up.

| Original | Required SHA-1 |
| --- | --- |
| Pokémon Red | `ea9bcae617fdf159b045185467ae58b2e4a48b9a` |
| Pokémon Blue | `d7037c83e1ae5b39bde3c30787637ba1d4c48ce2` |

In Windows PowerShell, check your file with:

```powershell
Get-FileHash -Algorithm SHA1 "C:\Games\Pokemon Red.gb"
```

The package's `CHECKSUMS.txt` includes the SHA-1 and SHA-256 of both required originals, both patched outputs and the patches. Flips also checks that the selected original matches. Do not bypass checksum failures.

The download contains patches and documentation only. Each patch is tested by applying it to its verified original and comparing the result byte for byte with the custom build. Emulator gameplay is a separate check.

Artifacts expire after 30 days. Rerun the workflow to generate another download. For a manual run, choose this workflow in Actions, select **Run workflow**, and choose the branch containing your sprite changes.

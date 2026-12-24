# Contributing to MedleyOS

Thanks for your interest. MedleyOS is a small project at an early stage, so bug reports, test results on real hardware and pull requests are all useful.

## Reporting a problem

Open an issue with:

- The edition (`medleyos` or `medleyos-nvidia`) and the output of `sudo bootc status`.
- Your hardware: CPU, graphics card, and whether you are on a virtual machine.
- What you did, what you expected and what happened.
- For anti-cheat problems, the full output of `sudo medleyos-check-anticheat`.

Results of the checklist in [docs/testing.md](docs/testing.md) are welcome too, especially on hardware nobody has tested yet.

## Making changes

1. Fork the repository and create a branch from `main`.
2. Make small, focused commits. Write commit messages in English, with a short summary line in the imperative ("Add Waydroid setup step", not "Added").
3. Validate both recipes:

    ```bash
    cargo install blue-build --locked
    bluebuild validate recipes/recipe.yml
    bluebuild validate recipes/recipe-nvidia.yml
    ```

4. Run the quick checks, which GitHub Actions also runs:

    ```bash
    shellcheck files/scripts/*.sh
    python3 -m unittest discover -s tests
    ```

    Run `shellcheck` on the Bash commands you change in `files/system/usr/bin/` too. If you change what a command prints or parses, add a test. If you add or change a text of the assistant or of the System Settings pages, update its Spanish catalog (`po/es/`); a test fails if a translation is missing.
5. Open a pull request against `main`. GitHub Actions builds both editions; the build must pass before review. Pull requests are merged by a maintainer after review; nobody pushes directly to `main`.
6. If the change affects what users see or do, test it in a virtual machine (see the README) and say in the pull request what you checked.

## Documentation and language

- Everything in the repository is in English: documentation, code comments, file names in `docs/` and commit messages.
- `README.es.md` is the Spanish translation of `README.md`. If you change the README, update the translation in the same pull request, or say in the pull request that it needs updating.
- Write documentation for any computer. Do not describe one specific machine; when hardware matters, give examples for several manufacturers.
- Record design decisions and their reasons in [docs/decisions.md](docs/decisions.md).

## Rules for what goes into the image

- Respect every component's license. No Windows components, no games, no Wallpaper Engine and no other paid software. Prefer free and open source software; proprietary software is only acceptable when its license allows redistribution (as with the Nvidia driver from Universal Blue), when it is installed from its official source (as with Steam from Flathub), or as an optional download from its vendor (as with the Epic Games Launcher).
- User apps go in as Flatpaks. RPM packages are only for things that need system integration (kernel, services, containers).
- Use the Fedora kernel and the kernel modules signed by Universal Blue. Do not add a custom kernel, custom kernel modules, or anything that requires users to enroll their own MOK: it breaks Easy Anti-Cheat Linux v2 support.
- Do not try to bypass any anti-cheat system.
- Nothing in the installation process may write to another operating system's EFI system partition.
- Never commit keys or secrets. The cosign private key lives only in the `SIGNING_SECRET` repository secret.

## Licenses

By contributing, you agree that your contribution is licensed under the [Apache License 2.0](LICENSE), the license of this repository. If you add a file adapted from another project, keep its copyright notice, check that its license is compatible, and mention the source in a comment and in the pull request.

Licenses for Windows, games and other paid software that users run on MedleyOS are each user's responsibility; the project does not provide or cover them.

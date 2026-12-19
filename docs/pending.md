# Pending

Blockers, and tasks only a repository maintainer can do. Remove an item once it is resolved.

## Validating the recipes without access to schema.blue-build.org (2026-12-19)

Both recipes pass validation. The cloud development session that wrote phase 1 cannot reach `schema.blue-build.org`, where `bluebuild validate` downloads its schemas. They were validated with the same schemas built locally from the `blue-build/schema` repository and a copy of `bluebuild` that reads them from there. GitHub Actions does the final check when it builds.

## Make the packages public

After the first build on `main`, change the visibility of the `medleyos` and `medleyos-nvidia` packages to public on GitHub (Packages > Package settings). Until then, `bluebuild generate-iso` and `bootc` need credentials to download the image.

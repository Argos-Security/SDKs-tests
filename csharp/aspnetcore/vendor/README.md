# Vendored C# SDK assemblies (temporary)

These two assemblies are snapshots of the Argos C# SDK because the SDK source
tree currently does **not compile** under the .NET 10 SDK
(`netstandard2.0` target, missing `System.Range`/`System.Index`, and two
`EventNormalizer` `object`/`string` overload errors). The integration demo is
still exercised end-to-end by CI; only the SDK build is skipped.

| File | Source | SHA-256 |
|---|---|---|
| `Argos.dll` | `argos-CSharp/src/Argos/bin/Debug/netstandard2.0/Argos.dll` | `b5c21b7d3c1ee2830d21b8908856e8b749164c4291d3fd96da2a0e9c887eff92` |
| `Argos.AspNetCore.dll` | `argos-CSharp/src/Argos.AspNetCore/bin/Debug/net8.0/Argos.AspNetCore.dll` | `501ae572c52e4c7f0da70abc5d0e3744e5cd4c2688f24ff5317d033fcfab3e22` |

Refresh these (and the checksums) when the SDK source build is fixed, then
switch `ArgosTestAspNetCore.csproj` back to `ProjectReference`.

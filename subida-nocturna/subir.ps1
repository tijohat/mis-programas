# Subida nocturna de un proyecto a GitHub. Guardar en <proyecto>/programas/subida-nocturna/
# La ejecuta el Programador de tareas de Windows cada noche.
# 1) Guarda todo lo nuevo (código, memoria y notas de Obsidian) en un commit.
# 2) Trae lo que se hizo en la nube (git pull) para que Obsidian y la memoria queden al día.
# 3) Lo sube a GitHub (git push).
# Los archivos sensibles deben estar en .gitignore y no se suben.

$ErrorActionPreference = 'Continue'
$repo = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$log  = Join-Path $PSScriptRoot 'ultima-subida.log'
Set-Location $repo

function Escribir($texto) { "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $texto" | Out-File $log -Append -Encoding utf8 }

"" | Out-File $log -Encoding utf8
Escribir "Inicio en $repo"

git add -A 2>&1 | Out-Null
$pendientes = git status --porcelain
if ($pendientes) {
    $fecha = Get-Date -Format 'yyyy-MM-dd'
    git commit -q -m "Subida automatica $fecha" 2>&1 | Out-Null
    Escribir "Commit creado: Subida automatica $fecha"
} else {
    Escribir "Sin cambios locales"
}

$pull = git pull --rebase 2>&1
Escribir "git pull: $pull"
if ($LASTEXITCODE -ne 0) {
    git rebase --abort 2>&1 | Out-Null
    Escribir "ERROR: el pull tuvo conflictos; no se subió nada. Revisar a mano."
    exit 1
}

$push = git push 2>&1
Escribir "git push: $push"
if ($LASTEXITCODE -ne 0) { Escribir "ERROR: no se pudo subir."; exit 1 }
Escribir "Listo"

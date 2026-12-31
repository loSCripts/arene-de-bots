# Active ou coupe le passage automatique sur ce PC (Planificateur de taches de Windows).
param([Parameter(Mandatory)][ValidateSet('activer', 'couper', 'verifier')][string]$Action)
$ErrorActionPreference = 'Stop'
$nom = 'Arene de bots'
$dossier = Split-Path $PSScriptRoot
$marque = Join-Path $dossier 'etat\.pc'

if ($Action -eq 'couper') {
    Unregister-ScheduledTask -TaskName $nom -Confirm:$false
    Remove-Item $marque -ErrorAction SilentlyContinue
    Write-Host 'Secours coupe : ce PC ne lance plus les bots.'
    return
}

$pythonw = Join-Path (Split-Path (Get-Command python).Source) 'pythonw.exe'
if (-not (Test-Path $pythonw)) { throw "Python est introuvable : $pythonw" }
$tache = @{
    Action   = New-ScheduledTaskAction -Execute $pythonw -Argument 'passage-pc.pyw' -WorkingDirectory $dossier
    Trigger  = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 15)
    Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 15)
}
if ($Action -eq 'verifier') {
    $objet = New-ScheduledTask @tache
    Write-Host "Tache prete, non installee : $($objet.Actions[0].Execute) $($objet.Actions[0].Arguments), toutes les $($objet.Triggers[0].Repetition.Interval)"
    return
}
if (Test-Path (Join-Path $dossier '.git')) { git -C $dossier pull --ff-only }
Register-ScheduledTask -TaskName $nom @tache -Force | Out-Null
New-Item -ItemType Directory -Force (Split-Path $marque) | Out-Null
New-Item -ItemType File -Force $marque | Out-Null
Write-Host 'Secours active : ce PC lance les bots toutes les 15 minutes. Laisse-le allume et sans mise en veille.'

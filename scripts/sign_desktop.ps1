param(
    [Parameter(Mandatory)][string]$Bundle,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-fA-F]{40}$')][string]$Thumbprint,
    [Parameter(Mandatory)][string]$TimestampUrl
)

$ErrorActionPreference = 'Stop'
$certificate = Get-ChildItem Cert:\CurrentUser\My -CodeSigningCert |
    Where-Object { $_.Thumbprint -eq $Thumbprint -and $_.HasPrivateKey }
if (-not $certificate) {
    throw 'The specified code-signing certificate with a private key is missing from CurrentUser\My.'
}

$files = Get-ChildItem -LiteralPath $Bundle -Recurse -File |
    Where-Object { $_.Extension -in '.exe', '.dll', '.pyd', '.ps1' }
foreach ($file in $files) {
    $signature = Get-AuthenticodeSignature -LiteralPath $file.FullName
    if ($signature.Status -eq 'NotSigned') {
        $signature = Set-AuthenticodeSignature -LiteralPath $file.FullName -Certificate $certificate -HashAlgorithm SHA256 -TimestampServer $TimestampUrl
        if (-not $signature.TimeStamperCertificate) {
            throw "Timestamp missing for $($file.FullName)."
        }
    }
    if ($signature.Status -ne 'Valid') {
        throw "Signature verification failed for $($file.FullName): $($signature.Status)."
    }
}

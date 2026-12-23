$req = [Net.HttpWebRequest]::Create("https://openrouter.ai/api/v1/models")
$req.GetResponse().Close()
$leaf = [Security.Cryptography.X509Certificates.X509Certificate2]$req.ServicePoint.Certificate
$chain = New-Object Security.Cryptography.X509Certificates.X509Chain
$chain.Build($leaf) | Out-Null
$chain.ChainElements | ForEach-Object { $_.Certificate.Subject }
$chain.ChainElements | Select-Object -Skip 1 | ForEach-Object { "-----BEGIN CERTIFICATE-----`n" + [Convert]::ToBase64String($_.Certificate.RawData, 'InsertLineBreaks') + "`n-----END CERTIFICATE-----" } | Add-Content netfree-ca.pem -Encoding ascii
$env:NODE_EXTRA_CA_CERTS = (Resolve-Path netfree-ca.pem).Path
python run_all.py

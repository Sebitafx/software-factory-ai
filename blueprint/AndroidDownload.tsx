import { useEffect, useState } from "react";
import { QRCodeSVG } from "qrcode.react";

export function AndroidDownload() {
  const [url, setUrl] = useState("");
  useEffect(() => {
    fetch("/api/android").then(r => r.json()).then(data => {
      if (data.download === "/android/__SLUG__.apk") setUrl(location.origin + data.download);
    }).catch(() => {});
  }, []);
  if (!url) return null;
  return <aside style={{display:"flex", gap:16, alignItems:"center", flexWrap:"wrap", padding:16,
      borderRadius:16, background:"#fff",color:"#1c423a",marginBlock:20}}>
    <QRCodeSVG value={url} size={116} marginSize={4} title="Descargar APK de __TITLE__" />
    <div><strong>__TITLE__ para Android</strong>
      <p>Escanea el QR mientras la demo esté activa.</p>
      <a style={{color:"inherit",textDecoration:"underline",fontWeight:700}} href={url} download>Descargar APK</a>
      <button style={{marginLeft:12}} onClick={async e => {
        const button = e.currentTarget;
        try {await navigator.clipboard.writeText(url); button.innerText = "Enlace copiado";}
        catch {window.prompt("Copia este enlace", url);}
      }}>Copiar enlace</button>
    </div>
  </aside>;
}

window.drawVideoControls = (() => {
  const icons = new Map();
  const cachedFrames = new WeakMap();
  let iconRevision = 0;
  const iconCanvas = document.createElement("canvas");
  const canvas = document.createElement("canvas");

  function readIcon(node) {
    const src = node.style.getPropertyValue("--icon").match(/url\((icons\/[-\w]+\.svg)\)/)?.[1];
    if (!src) return null;
    if (!icons.has(src)) {
      const image = new Image();
      image.onload=()=>{iconRevision++;};
      image.src = src;
      icons.set(src,image);
    }
    const image = icons.get(src);
    return image.complete && image.naturalWidth ? image : null;
  }

  function text(context,node,origin,textValue = node.textContent.trim()) {
    if (!textValue) return;
    const box = node.getBoundingClientRect();
    const style = getComputedStyle(node);
    if (!box.width || !box.height || style.visibility==="hidden") return;
    context.font = style.fontWeight + " " + style.fontSize + " " + style.fontFamily;
    context.textBaseline = "middle";
    context.fillStyle = style.color;
    context.shadowColor = "#000";
    context.shadowBlur = 5;
    let visible = textValue;
    if (context.measureText(visible).width > box.width) {
      while (visible && context.measureText(visible+"…").width > box.width) visible = visible.slice(0,-1);
      visible += "…";
    }
    const x = box.left-origin.x;
    const y = box.top-origin.y+box.height/2;
    context.fillText(visible,x,y);
    context.shadowBlur = 0;
  }

  function bounds(node,origin) {
    const box = node.getBoundingClientRect();
    return [box.left-origin.x,box.top-origin.y,box.width,box.height];
  }

  function focus(context,node,x,y,width,height) {
    if (!node.matches(":focus-visible")) return;
    const length = node.matches("input") ? Math.min(width-4,32) : Math.min(width-4,16);
    context.fillStyle = "#070c18";
    context.fillRect(x+(width-length)/2-1,y+height-5,length+2,4);
    context.fillStyle = "#a6e6f3";
    context.shadowColor = "#000";
    context.shadowBlur = 3;
    context.fillRect(x+(width-length)/2,y+height-4,length,2);
    context.shadowBlur = 0;
  }

  function paintButton(context,button,origin,scale) {
    const [x,y,width,height] = bounds(button,origin);
    if (!width || !height) return;
    context.fillStyle = "#00000001"; // A near-invisible hit area for the native window.
    if (!button.disabled) context.fillRect(x,y,width,height);
    context.globalAlpha = button.disabled ? .45 : 1;
    if (button.matches(".primary,.secondary,.vod-frame .icon-button")) {
      const style = getComputedStyle(button);
      context.fillStyle = style.backgroundColor;
      context.beginPath();
      context.roundRect(x,y,width,height,parseFloat(style.borderTopLeftRadius) || 0);
      context.fill();
    }
    for (const node of button.querySelectorAll("i[data-lucide]")) {
      const image = readIcon(node);
      const [left,top,w,h] = bounds(node,origin);
      if (!image || !w || !h) continue;
      iconCanvas.width=Math.ceil(w*scale);
      iconCanvas.height=Math.ceil(h*scale);
      const icon = iconCanvas.getContext("2d");
      const style = getComputedStyle(node);
      if (style.transform !== "none") {
        icon.translate(iconCanvas.width,0);
        icon.scale(-1,1);
      }
      icon.drawImage(image,0,0,iconCanvas.width,iconCanvas.height);
      icon.globalCompositeOperation = "source-in";
      icon.fillStyle = style.color;
      icon.fillRect(0,0,iconCanvas.width,iconCanvas.height);
      context.shadowColor = "#000";
      context.shadowBlur = 4;
      context.drawImage(iconCanvas,left,top,w,h);
      context.shadowBlur = 0;
    }
    const label = button.querySelector("[data-overlay-label]");
    if (label) text(context,label,origin);
    focus(context,button,x,y,width,height);
    context.globalAlpha = 1;
  }

  function paintRange(context,node,origin) {
    const [x,y,width,height] = bounds(node,origin);
    if (width<14 || !height) return;
    context.fillStyle = "#00000001";
    if (!node.disabled) context.fillRect(x,y,width,height);
    const fraction = (Number(node.value)-Number(node.min)) / (Number(node.max)-Number(node.min) || 1);
    const center = y+height/2;
    const marker = x+6+(width-12)*fraction;
    const isVod = Boolean(node.closest(".vod-overlay"));
    const thickness = isVod ? 3 : 4;
    context.globalAlpha = node.disabled ? .45 : 1;
    context.shadowColor = "#000";
    context.shadowBlur = 4;
    context.fillStyle = isVod ? "#ffffff65" : "#ffffff8c";
    context.beginPath();
    context.roundRect(x+6,center-thickness/2,width-12,thickness,thickness/2);
    context.fill();
    context.fillStyle = "#69e7ff";
    if (marker>x+6) {
      context.beginPath();
      context.roundRect(x+6,center-thickness/2,marker-x-6,thickness,thickness/2);
      context.fill();
    }
    context.beginPath();
    context.arc(marker,center,5,0,2*Math.PI);
    context.fill();
    context.shadowBlur = 0;
    focus(context,node,x,y,width,height);
    context.globalAlpha = 1;
  }

  return function drawVideoControls(controls,scale) {
    const frames = [];
    for (const [index,overlay] of controls.entries()) {
      const box = overlay.getBoundingClientRect();
      const style=getComputedStyle(overlay);
      if (!box.width || !box.height || style.visibility==="hidden") continue;
      const left = Math.floor(box.left*scale);
      const top = Math.floor(box.top*scale);
      const nodes=[...overlay.querySelectorAll("button,input[type=range],[data-overlay-text]")];
      const animation=overlay.matches(".vod-loading") && !matchMedia("(prefers-reduced-motion: reduce)").matches;
      const signature=JSON.stringify([index,scale,left,top,box.width,box.height,iconRevision,overlay.className,
        animation ? Math.floor(performance.now()/90) : 0,
        nodes.map(node=>[node.hidden,node.matches(":focus-visible"),node.matches(":hover"),node.disabled,node.value,
          node.matches("button") ? getComputedStyle(node).backgroundColor : null,
          node.getAttribute("aria-pressed"),node.getAttribute("aria-expanded"),node.textContent,
          [...node.querySelectorAll("i[data-lucide]")].map(icon=>{
            if (icon.closest("[hidden]")) return null;
            const style=getComputedStyle(icon);
            return [icon.style.getPropertyValue("--icon"),style.color,style.scale];
          })]),
        overlay.matches("[data-overlay-text]") ? overlay.textContent : ""]);
      const saved=cachedFrames.get(overlay);
      if (saved?.signature===signature) {
        frames.push(saved.frame);
        continue;
      }
      canvas.width = Math.ceil(box.right*scale)-left;
      canvas.height = Math.ceil(box.bottom*scale)-top;
      const origin = {x:left/scale,y:top/scale};
      const context = canvas.getContext("2d");
      context.scale(scale,scale);
      if (overlay.matches(".vod-loading")) {
        const angle = matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : performance.now() / 800 * Math.PI * 2;
        context.lineWidth = 3;
        for (const [start,end,color] of [[0,Math.PI*2,"#ffffff40"],[angle,angle+Math.PI/2,"#69e7ff"]]) {
          context.beginPath();
          context.strokeStyle = color;
          context.arc(box.width/2,box.height/2,box.width/2-2,start,end);
          context.stroke();
        }
      } else if (overlay.matches("[data-overlay-panel],.vod-message:not(:has([data-vod-paused]:not([hidden])))")) {
        context.fillStyle = getComputedStyle(overlay).backgroundColor;
        context.beginPath();
        context.roundRect(0,0,box.width,box.height,8);
        context.fill();
      } else if (overlay.matches(".on-air")) {
        context.fillStyle = "#a9233c";
        context.beginPath();
        context.roundRect(0,0,box.width,box.height,6);
        context.fill();
      }
      for (const node of nodes) {
        if (node.matches("button")) paintButton(context,node,origin,scale);
        else if (node.matches("input")) paintRange(context,node,origin);
        else if (!overlay.matches(".vod-loading")) text(context,node,origin);
      }
      if (overlay.matches("[data-overlay-text]")) text(context,overlay,origin);
      const frame=[index,left,top,canvas.toDataURL().split(",",2)[1]];
      cachedFrames.set(overlay,{signature,frame});
      frames.push(frame);
    }
    return frames;
  };
})();

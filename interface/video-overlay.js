window.drawVideoControls = (() => {
  const icons = new Map();
  const iconCanvas = document.createElement("canvas");
  const canvas = document.createElement("canvas");

  function readIcon(node) {
    const src = node.style.getPropertyValue("--icon").match(/url\((icons\/[-\w]+\.svg)\)/)?.[1];
    if (!src) return null;
    if (!icons.has(src)) {
      const image = new Image();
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
    if (button.matches(".primary,.secondary")) {
      context.fillStyle = button.matches(".primary") ? "#69e7ff" : "#17354d";
      context.beginPath();
      context.roundRect(x,y,width,height,7);
      context.fill();
    }
    for (const node of button.querySelectorAll("i[data-lucide]")) {
      const image = readIcon(node);
      const [left,top,w,h] = bounds(node,origin);
      if (!image || !w || !h) continue;
      iconCanvas.width=Math.ceil(w*scale);
      iconCanvas.height=Math.ceil(h*scale);
      const icon = iconCanvas.getContext("2d");
      if (getComputedStyle(node).transform !== "none") {
        icon.translate(iconCanvas.width,0);
        icon.scale(-1,1);
      }
      icon.drawImage(image,0,0,iconCanvas.width,iconCanvas.height);
      icon.globalCompositeOperation = "source-in";
      icon.fillStyle = button.matches("[aria-pressed=true],[aria-expanded=true]") ? "#a6e6f3" : "#fff";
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
    context.globalAlpha = node.disabled ? .45 : 1;
    context.shadowColor = "#000";
    context.shadowBlur = 4;
    context.fillStyle = "#ffffff8c";
    context.fillRect(x+6,center-2,width-12,4);
    context.fillStyle = "#69e7ff";
    context.fillRect(x+6,center-2,Math.max(0,marker-x-6),4);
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
      if (!box.width || !box.height || getComputedStyle(overlay).visibility==="hidden") continue;
      const left = Math.floor(box.left*scale);
      const top = Math.floor(box.top*scale);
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
      } else if (overlay.matches("[data-overlay-panel],.vod-message")) {
        context.fillStyle = "#101a30f5";
        context.beginPath();
        context.roundRect(0,0,box.width,box.height,8);
        context.fill();
      } else if (overlay.matches(".on-air")) {
        context.fillStyle = "#a9233c";
        context.beginPath();
        context.roundRect(0,0,box.width,box.height,6);
        context.fill();
      }
      for (const node of overlay.querySelectorAll("button,input[type=range],[data-overlay-text]")) {
        if (node.matches("button")) paintButton(context,node,origin,scale);
        else if (node.matches("input")) paintRange(context,node,origin);
        else if (!overlay.matches(".vod-loading")) text(context,node,origin);
      }
      if (overlay.matches("[data-overlay-text]")) text(context,overlay,origin);
      frames.push([index,left,top,canvas.toDataURL().split(",",2)[1]]);
    }
    return frames;
  };
})();


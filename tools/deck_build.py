#!/usr/bin/env python3
"""Build a self-contained 3D HTML deck from a JSON outline.

Usage:
    python3 deck_build.py outline.json -o deck.html
    python3 deck_build.py outline.json -o deck.html --offline

The outline is a JSON object:
  title: str
  theme: {bg, ink, accent}
  slides: [{id, title, subtitle, note, scene, fx}]
      scene: one of 14 scene atoms (curve/tower/swarm/particles/grid/orbit/pulse/wave/
             scanline/glow/helix/dominoes/starfield/rain/selectbox)
      fx: {post:{exposure,tone,contrast,vignette,grain,ca,fade}, text:{style,grain,stagger,rot,wave},
           scene:[...], camera:{parallax,fovZoom,roll,shake,dolly}}
  transition: {type: portal|fade|wipe|dissolve, duration}
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

THREE_VERSION = "0.187.0"
THREE_CDN = f"https://unpkg.com/three@{THREE_VERSION}/build/three.module.js"

TEMPLATE = r'''
<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
:root{--bg:__BG__;--ink:__INK__;--accent:__ACCENT__;--dim:#8895a8;font:16px/1.5 system-ui,-apple-system,"PingFang SC",sans-serif}
*{box-sizing:border-box}html,body{margin:0;height:100%;overflow:hidden;background:var(--bg);color:var(--ink)}
#stage{position:fixed;inset:0;width:100%;height:100%;display:block}
#hud{position:fixed;left:24px;bottom:20px;z-index:5;pointer-events:none}
#hud .kicker{font:11px/1 ui-monospace,monospace;letter-spacing:.18em;color:var(--accent);text-transform:uppercase}
#hud .title{font-size:clamp(18px,2.2vw,30px);font-weight:600;letter-spacing:-.02em;margin:6px 0 3px}
#hud .sub{font-size:clamp(12px,1.4vw,17px);color:var(--dim)}
#dots{position:fixed;right:24px;bottom:24px;z-index:5;display:flex;gap:7px}
#dots i{width:7px;height:7px;border-radius:50%;background:#ffffff33;transition:.3s}
#dots i.on{background:var(--accent);transform:scale(1.5)}
#tip{position:fixed;right:24px;top:20px;z-index:5;font:12px/1.4 -apple-system,"PingFang SC","Microsoft YaHei",system-ui,sans-serif;color:var(--dim);letter-spacing:.02em;text-align:right;white-space:nowrap}
.note{position:fixed;left:24px;top:20px;z-index:5;font:12px/1.6 ui-monospace,monospace;color:var(--dim);max-width:50vw;display:none}
body.notes .note{display:block}
</style>
</head>
<body>
<canvas id="stage"></canvas>
<div id="hud"><div class="kicker" id="kicker"></div><div class="title" id="title"></div><div class="sub" id="sub"></div></div>
<div id="dots"></div><div id="tip">← → 翻页 · N 备注 · 资料 apec.org</div><div class="note" id="note"></div>
<script type="module">
import * as THREE from '__THREE_URL__';
const DATA = __DATA__;
const canvas = document.getElementById('stage');
const renderer = new THREE.WebGLRenderer({canvas,antialias:true,alpha:true});
renderer.setPixelRatio(Math.min(devicePixelRatio,2));
const camera = new THREE.PerspectiveCamera(45,1,0.1,1000);
const clock = new THREE.Clock();
const lerp=(a,b,t)=>a+(b-a)*t;
const clamp=x=>Math.max(0,Math.min(1,x));
const ease=t=>{t=clamp(t);return t<.5?4*t*t*t:1-Math.pow(-2*t+2,3)/2;};
const el=id=>document.getElementById(id);
const accent=new THREE.Color(DATA.theme?.accent||'#5eead4');

/* ---- 字形图集文字（支持 style 原子） ---- */
class GlyphText {
  constructor(text,color,size=140){
    this.glyphs=[];this.mats=[];
    const mc=document.createElement('canvas').getContext('2d');
    const font=`700 ${size}px system-ui,-apple-system,"PingFang SC",sans-serif`;
    mc.font=font;let x=0;
    for(const ch of text){const w=mc.measureText(ch).width||size*.5;this.glyphs.push({ch,x,w});x+=w+2;}
    this.totalW=x;
    const pad=4,W=Math.ceil(this.totalW)+pad*2,H=Math.ceil(size*1.35)+pad*2;
    const atlas=document.createElement('canvas');atlas.width=W;atlas.height=H;
    const ctx=atlas.getContext('2d');ctx.font=font;ctx.fillStyle='#fff';ctx.textBaseline='top';
    for(const g of this.glyphs){
      ctx.fillText(g.ch,pad+g.x,pad);g.u=(pad+g.x)/W;g.v=pad/H;g.uw=Math.min(g.w/W,1);g.vh=Math.min(size*1.25/H,1);
    }
    this.texture=new THREE.CanvasTexture(atlas);
    this.texture.minFilter=THREE.LinearFilter;this.texture.generateMipmaps=false;this.texture.flipY=false;
    const group=new THREE.Group(),n=this.glyphs.length;
    const vs=`
      precision highp float;varying vec2 vUv;varying float vA;varying float vBlur;
      uniform float uProgress,uStagger,uSkew,uRot,uWave,uTime,uStyle,uDelay;
      void main(){
        vUv=uv;
        float d=uDelay*uStagger;
        float local=clamp((uProgress-d)/(1.-d+.001),0.,1.);
        float e=local<.5?4.*local*local*local:1.-pow(-2.*local+2.,3.)/2.;
        vA=e;vBlur=0.;
        vec3 p=position;
        int st=int(uStyle+0.5);
        if(st==0)p.y-=(1.-e)*1.2;
        else if(st==1)vBlur=(1.-e)*.5;
        else if(st==2)p.y+=(1.-e)*1.5;
        else if(st==4){if(uDelay>uProgress)vA=0.;}
        p.x+=p.y*uSkew;
        float si=sin(uRot),co=cos(uRot);p.xy=vec2(p.x*co-p.y*si,p.x*si+p.y*co);
        p.y+=sin(uTime*2.+uDelay*10.)*uWave;
        gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);
      }`;
    const fs=`
      precision highp float;uniform sampler2D tAtlas;uniform vec3 uColor;uniform float uAlpha;
      varying vec2 vUv;varying float vA;varying float vBlur;
      void main(){
        float a=texture2D(tAtlas,vUv).a;
        if(vBlur>.01){a=0.;for(int k=0;k<7;k++){float f=float(k)/6.;a+=texture2D(tAtlas,vUv+vec2(f-.5,0.)*vBlur*.02).a;}a/=7.;}
        float alpha=a*vA*uAlpha;
        if(alpha<.02)discard;
        gl_FragColor=vec4(uColor*alpha,alpha);
      }`;
    for(let i=0;i<n;i++){
      const g=this.glyphs[i];
      const geo=new THREE.PlaneGeometry(1,1);
      const uv=geo.attributes.uv.array;
      uv[0]=g.u;uv[1]=g.v;uv[2]=g.u+g.uw;uv[3]=g.v;
      uv[4]=g.u;uv[5]=g.v+g.vh;uv[6]=g.u+g.uw;uv[7]=g.v+g.vh;
      const mat=new THREE.ShaderMaterial({
        uniforms:{tAtlas:{value:this.texture},uProgress:{value:0},uColor:{value:new THREE.Color(color)},
          uStyle:{value:0},uStagger:{value:.5},uSkew:{value:0},uRot:{value:0},uWave:{value:0},uTime:{value:0},uDelay:{value:n>1?i/(n-1):0},uAlpha:{value:1}},
        vertexShader:vs,fragmentShader:fs,transparent:true,depthTest:false,depthWrite:false,side:THREE.DoubleSide,premultipliedAlpha:true,blending:THREE.CustomBlending,blendSrc:THREE.OneFactor,blendDst:THREE.OneMinusSrcAlphaFactor
      });
      const mesh=new THREE.Mesh(geo,mat);
      mesh.scale.set(g.w/size,1.25,1);
      mesh.position.set(g.x/size-this.totalW/(2*size),0,0);
      mesh.renderOrder=10;
      group.add(mesh);this.mats.push(mat);
    }
    this.mesh=group;
    // 代理 uniforms，让 fx.text 设置代码沿用
    this.material={uniforms:this.mats.length?this.mats[0].uniforms:{}};
  }
  animate(p,t){for(const m of this.mats){m.uniforms.uProgress.value=p;m.uniforms.uTime.value=t;}}
}

/* ---- POST 后处理原子（render target + bloom + 合成 shader） ---- */
const PostFX=(()=>{
  const mat=new THREE.ShaderMaterial({
    uniforms:{tA:{value:null},uRes:{value:new THREE.Vector2(1,1)},uExp:{value:1},uTone:{value:1},
      uCon:{value:1},uSat:{value:1},uVig:{value:0},uGrain:{value:0},uCA:{value:0},uHal:{value:0},uFade:{value:0},
      uLift:{value:new THREE.Vector3()},uGain:{value:new THREE.Vector3(1,1,1)},uFadeC:{value:new THREE.Vector3()},uTime:{value:0}},
    vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}',
    fragmentShader:`precision highp float;
      uniform sampler2D tA;uniform vec2 uRes;uniform float uExp,uTone,uCon,uSat,uVig,uGrain,uCA,uHal,uFade,uTime;
      uniform vec3 uLift,uGain,uFadeC;varying vec2 vUv;
      float hash(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
      float luma(vec3 c){return dot(c,vec3(.2126,.7152,.0722));}
      vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
      void main(){
        vec2 d=vUv-.5;vec3 c;
        if(uCA>.0001){vec2 k=d*dot(d,d)*uCA;c=vec3(texture2D(tA,vUv-k).r,texture2D(tA,vUv).g,texture2D(tA,vUv+k).b);}
        else c=texture2D(tA,vUv).rgb;
        c=max(c,0.)*uExp;
        if(uTone>1.5)c=aces(c);
        c=pow(max(c,0.),vec3(1./2.2));
        c=(c-.5)*uCon+.5;c=mix(vec3(luma(c)),c,uSat);
        c=c*uGain+uLift*(1.-c);
        c*=1.-uVig*smoothstep(.25,1.05,length(d*vec2(uRes.x/uRes.y,1.)*1.1));
        c=mix(c,uFadeC,uFade);
        if(uGrain>0.){float n=hash(vec3(gl_FragCoord.xy,fract(uTime*7.3)*97.));c+=(n-.5)*uGrain*(1.-abs(luma(c)-.5));}
        gl_FragColor=vec4(clamp(c,0.,1.),1.);
      }`,depthTest:false,depthWrite:false
  });
  const sc=new THREE.Scene(),cam=new THREE.OrthographicCamera(-1,1,1,-1,0,1);
  sc.add(new THREE.Mesh(new THREE.PlaneGeometry(2,2),mat));
  const DEFAULT={exposure:1,tone:'agx',contrast:1,saturation:1,vignette:0,grain:0,ca:0,halation:0,
    lift:[0,0,0],gain:[1,1,1],fade:0,fadeColor:[0,0,0]};
  return (renderer,src,dst,cfg,t)=>{
    const o=Object.assign({},DEFAULT,cfg||{});
    mat.uniforms.tA.value=src.texture;mat.uniforms.uRes.value.set(src.width,src.height);
    mat.uniforms.uExp.value=o.exposure;mat.uniforms.uTone.value=o.tone==='aces'?2:o.tone==='none'?0:1;
    mat.uniforms.uCon.value=o.contrast;mat.uniforms.uSat.value=o.saturation;
    mat.uniforms.uVig.value=o.vignette;mat.uniforms.uGrain.value=o.grain;
    mat.uniforms.uCA.value=o.ca;mat.uniforms.uHal.value=o.halation;
    mat.uniforms.uFade.value=o.fade;
    mat.uniforms.uLift.value.set(...o.lift);mat.uniforms.uGain.value.set(...o.gain);
    mat.uniforms.uFadeC.value.set(...o.fadeColor);mat.uniforms.uTime.value=t;
    renderer.setRenderTarget(dst);renderer.render(sc,cam);
  };
})();

/* ---- SCENE 场景原子注册表 ---- */
const SceneAtoms = {
  swarm(g,ac,t){const geo=new THREE.IcosahedronGeometry(1,1),mat=new THREE.MeshStandardMaterial({color:ac,roughness:.4,metalness:.5});
    const inst=new THREE.InstancedMesh(geo,mat,240),d=new THREE.Object3D();
    for(let i=0;i<240;i++){const a=i*2.399963,r=Math.sqrt(i/240)*7;d.position.set(Math.cos(a)*r,Math.sin(a)*r*.5,Math.sin(a*2)*2);d.rotation.set(a,a*.5,0);d.scale.setScalar(.04+.08*(i%5)/5);d.updateMatrix();inst.setMatrixAt(i,d.matrix);}
    g.add(inst);return t=>{inst.rotation.y=t*.05;};},
  tower(g,ac,t){const geo=new THREE.IcosahedronGeometry(1,2),mat=new THREE.MeshStandardMaterial({color:ac,roughness:.4,metalness:.5});
    const ms=[];for(let i=0;i<14;i++){const m=new THREE.Mesh(geo,mat);m.position.set((i-7)*.8,Math.exp(i/5)*.4-1,0);m.scale.setScalar(.25+.05*i);ms.push(m);g.add(m);}
    return t=>{ms.forEach((m,i)=>m.rotation.y=t*.1+i*.02);};},
  particles(g,ac){const n=700,pos=new Float32Array(n*3);
    for(let i=0;i<n;i++){const a=i*2.399963,r=Math.sqrt(i/n)*14;pos[i*3]=Math.cos(a)*r;pos[i*3+1]=Math.sin(a)*r*.6;pos[i*3+2]=(i%17)-8;}
    const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.BufferAttribute(pos,3));
    const pts=new THREE.Points(geo,new THREE.PointsMaterial({color:ac,size:.06,transparent:true,opacity:.85}));g.add(pts);
    return t=>{pts.rotation.y=t*.03;};},
  grid(g,ac){const h=new THREE.GridHelper(24,24,ac,ac.clone().multiplyScalar(.3));h.rotation.x=Math.PI/2;h.position.z=-4;g.add(h);
    const geo=new THREE.IcosahedronGeometry(1,1),mat=new THREE.MeshStandardMaterial({color:ac,wireframe:true});const ms=[];
    for(let i=0;i<9;i++){const m=new THREE.Mesh(geo,mat);m.position.set((i-4)*1.6,0,-1);ms.push(m);g.add(m);}
    return t=>{ms.forEach((m,i)=>m.position.y=Math.sin(t+i*.6)*1.2);};},
  orbit(g,ac){const geo=new THREE.IcosahedronGeometry(1,2),mat=new THREE.MeshStandardMaterial({color:ac,roughness:.35,metalness:.6});
    const core=new THREE.Mesh(geo,mat);core.scale.setScalar(1.2);g.add(core);const rings=[];
    for(let i=0;i<5;i++){const m=new THREE.Mesh(geo,mat.clone());m.scale.setScalar(.3);const r=new THREE.Group();r.rotation.set(i*.6,i*1.1,0);m.position.set(3+i*.4,0,0);r.add(m);g.add(r);rings.push(r);}
    return t=>{rings.forEach((r,i)=>r.rotation.y=t*(.3+i*.1));core.rotation.y=t*.2;};},
  pulse(g,ac){const geo=new THREE.RingGeometry(1,1.05,64);const ms=[];
    for(let i=0;i<6;i++){const m=new THREE.Mesh(geo,new THREE.MeshBasicMaterial({color:ac,side:THREE.DoubleSide,transparent:true}));m.position.z=-2+i*.2;ms.push(m);g.add(m);}
    return t=>{ms.forEach((m,i)=>{const s=.5+((t*.5+i*.3)%2);m.scale.setScalar(s);m.material.opacity=1-s/2.5;});};},
  wave(g,ac){const geo=new THREE.PlaneGeometry(30,16,24,12),mat=new THREE.MeshBasicMaterial({color:ac,wireframe:true,transparent:true,opacity:.22,depthWrite:false});
    const m=new THREE.Mesh(geo,mat);m.rotation.x=-Math.PI/3;m.position.set(0,-2.5,-6);g.add(m);
    return t=>{const p=geo.attributes.position.array;for(let i=0;i<p.length;i+=3)p[i+2]=Math.sin(p[i]*.4+t*1.5)*Math.cos(p[i+1]*.4+t)*.6;geo.attributes.position.needsUpdate=true;};},
  scanline(g,ac){const mat=new THREE.ShaderMaterial({uniforms:{uTime:{value:0},uColor:{value:ac}},
      vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader:`precision highp float;uniform float uTime;uniform vec3 uColor;varying vec2 vUv;
        void main(){float f=fract(vUv.y*8.-uTime*.3);float l=1.-smoothstep(0.,.02,min(f,1.-f));float g=step(.98,fract(vUv.y*180.))*.06;float a=l*.15+g;gl_FragColor=vec4(uColor*a,a);}`,
      transparent:true,depthWrite:false,blending:THREE.AdditiveBlending});
    const m=new THREE.Mesh(new THREE.PlaneGeometry(18,10),mat);m.position.z=-6;g.add(m);return t=>{mat.uniforms.uTime.value=t;};},
  glow(g,ac){const mat=new THREE.ShaderMaterial({uniforms:{uTime:{value:0},uColor:{value:ac}},
      vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader:`precision highp float;uniform float uTime;uniform vec3 uColor;varying vec2 vUv;
        void main(){vec2 p=vUv-.5;float r=length(p);float edge=1.-smoothstep(.16,.44,r);float d=length(p*vec2(2.0,1.4));float g=exp(-d*d*7.)*edge*edge*(.6+.4*sin(uTime*1.3));gl_FragColor=vec4(uColor*g,g);}`,
      transparent:true,depthWrite:false,blending:THREE.AdditiveBlending});
    const m=new THREE.Mesh(new THREE.PlaneGeometry(16,9),mat);m.position.z=-4;g.add(m);return t=>{mat.uniforms.uTime.value=t;m.quaternion.copy(camera.quaternion);};},
  helix(g,ac){const geo=new THREE.IcosahedronGeometry(1,1),mat=new THREE.MeshStandardMaterial({color:ac,roughness:.4});
    const inst=new THREE.InstancedMesh(geo,mat,80),d=new THREE.Object3D();
    for(let i=0;i<80;i++){const a=i*.4,y=(i-40)*.15;d.position.set(Math.cos(a)*2.5,y,Math.sin(a)*2.5);d.scale.setScalar(.2);d.updateMatrix();inst.setMatrixAt(i,d.matrix);}
    g.add(inst);return t=>{inst.rotation.y=t*.4;};},
  dominoes(g,ac){const geo=new THREE.BoxGeometry(.4,1.2,.15),mat=new THREE.MeshStandardMaterial({color:ac,roughness:.5});
    const inst=new THREE.InstancedMesh(geo,mat,30),d=new THREE.Object3D();g.add(inst);
    return t=>{for(let i=0;i<30;i++){d.position.set((i-15)*.55,-1.5,0);d.rotation.z=-clamp(t*.8-i*.1,0,1)*1.2;d.updateMatrix();inst.setMatrixAt(i,d.matrix);}inst.instanceMatrix.needsUpdate=true;};},
  starfield(g,ac){const n=1200,pos=new Float32Array(n*3);
    for(let i=0;i<n;i++){pos[i*3]=(Math.random()-.5)*60;pos[i*3+1]=(Math.random()-.5)*40;pos[i*3+2]=-Math.random()*40;}
    const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.BufferAttribute(pos,3));
    const pts=new THREE.Points(geo,new THREE.PointsMaterial({color:ac,size:.12,transparent:true}));g.add(pts);
    return t=>{pts.rotation.y=t*.008;pts.position.z=(t*.5)%10;};},
  rain(g,ac){const n=400,pos=new Float32Array(n*3);
    for(let i=0;i<n;i++){pos[i*3]=(Math.random()-.5)*30;pos[i*3+1]=(Math.random()-.5)*20;pos[i*3+2]=(Math.random()-.5)*10;}
    const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.BufferAttribute(pos,3));
    const pts=new THREE.Points(geo,new THREE.PointsMaterial({color:ac,size:.08,transparent:true,opacity:.7}));g.add(pts);
    return (t,dt)=>{const p=geo.attributes.position.array;for(let i=1;i<p.length;i+=3){p[i]-=dt*8;if(p[i]<-10)p[i]=10;}geo.attributes.position.needsUpdate=true;};},
  selectbox(g,ac){const mat=new THREE.ShaderMaterial({uniforms:{uTime:{value:0},uColor:{value:ac},uA:{value:1}},
      vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader:`precision highp float;uniform vec3 uColor;uniform float uA;varying vec2 vUv;
        void main(){vec2 d=min(vUv,1.-vUv);float e=step(.02,min(d.x,d.y));float h=step(.97,max(d.x,d.y));float c=step(.85,min(d.x,d.y))*(1.-e);gl_FragColor=vec4(uColor,(h*.5+c)*uA);}`,
      transparent:true,depthWrite:false});
    const m=new THREE.Mesh(new THREE.PlaneGeometry(1,1),mat);m.scale.set(8,4,1);g.add(m);return t=>{mat.uniforms.uA.value=.6+.4*Math.sin(t*2);};},
  curve(g,ac){const geo=new THREE.IcosahedronGeometry(1,2),mat=new THREE.MeshStandardMaterial({color:ac,roughness:.4,metalness:.5});
    const ms=[];for(let i=0;i<6;i++){const m=new THREE.Mesh(geo,mat);m.position.set(Math.sin(i*1.7)*3,Math.cos(i*1.3)*2,Math.sin(i)*2);m.scale.setScalar(.4+.12*i);ms.push(m);g.add(m);}
    return t=>{ms.forEach((m,i)=>m.rotation.y=t*.12+i*.03);};}
};
const TEXT_STYLES=['rise','blur','drop','fade','typewriter'];

/* ---- CAMERA 相机运动原子 ---- */
const mouse={x:0,y:0};
addEventListener('pointermove',e=>{mouse.x=(e.clientX/innerWidth-.5)*2;mouse.y=-(e.clientY/innerHeight-.5)*2;},{passive:true});
function applyCamera(cfg,t,p){
  const o=Object.assign({parallax:0,fovZoom:0,roll:0,shake:0,dolly:0,fov:45},cfg||{});
  if(o.parallax){p.x+=mouse.x*o.parallax;p.y+=mouse.y*o.parallax;}
  if(o.dolly)p.z+=Math.sin(t*.3)*o.dolly;
  if(o.shake){p.x+=(Math.random()-.5)*o.shake;p.y+=(Math.random()-.5)*o.shake;}
  camera.position.copy(p);camera.lookAt(0,Math.sin(t*.2)*.3,0);
  camera.rotation.z=o.roll?Math.sin(t*.4)*o.roll:0;
  const fov=o.fov+(o.fovZoom?Math.sin(t*.5)*o.fovZoom:0);
  if(Math.abs(camera.fov-fov)>.01){camera.fov=fov;camera.updateProjectionMatrix();}
}

/* ---- AUDIO 程序化音效原子 ---- */
const AudioFX=(()=>{
  let ctx=null;
  const ensure=()=>{if(!ctx)ctx=new (window.AudioContext||window.webkitAudioContext)();return ctx;};
  const tone=(freq,dur,type='sine',gain=.08)=>{
    const c=ensure(),o=c.createOscillator(),g=c.createGain();o.type=type;o.frequency.value=freq;g.gain.value=gain;
    o.connect(g);g.connect(c.destination);o.start();g.gain.exponentialRampToValueAtTime(.001,c.currentTime+dur);o.stop(c.currentTime+dur);
  };
  const noise=(dur,gain,f0,f1)=>{
    const c=ensure(),n=c.sampleRate*dur,buf=c.createBuffer(1,n,c.sampleRate),d=buf.getChannelData(0);
    for(let i=0;i<n;i++)d[i]=(Math.random()*2-1)*gain;
    const s=c.createBufferSource();s.buffer=buf;const f=c.createBiquadFilter();f.type='bandpass';f.frequency.value=f0;f.Q.value=1;
    s.connect(f);f.connect(c.destination);s.start();f.frequency.linearRampToValueAtTime(f1,c.currentTime+dur);
  };
  const map={
    type:()=>tone(1800,.03,'square',.04),
    select:()=>{tone(660,.08);setTimeout(()=>tone(990,.1,'sine',.06),60);},
    shimmer:()=>{tone(880,.5,'sine',.05);tone(1320,.4,'sine',.03);tone(1760,.3,'sine',.02);},
    creak:()=>noise(.4,.12,180,900),
    sub:()=>tone(55,.3,'sine',.15),
    whoosh:()=>noise(.8,.1,300,2900)
  };
  return {ensure,play(n){if(map[n])try{map[n]()}catch(e){}}};
})();

/* ---- TRANSITION 转场 shader ---- */
const transMat=new THREE.ShaderMaterial({
  uniforms:{tA:{value:null},tB:{value:null},uH:{value:new THREE.Matrix3()},uP:{value:0},uMode:{value:0}},
  vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}',
  fragmentShader:`precision highp float;
    uniform sampler2D tA,tB;uniform mat3 uH;uniform float uP,uMode;varying vec2 vUv;
    float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
    void main(){
      vec4 a=texture2D(tA,vUv);
      if(uMode<.5){gl_FragColor=a;return;}
      if(uMode<1.5){vec3 q=uH*vec3(vUv*2.-1.,1.);vec2 c=q.xy/max(q.z,1e-4);
        float inside=step(-1.,c.x)*step(c.x,1.)*step(-1.,c.y)*step(c.y,1.);
        gl_FragColor=mix(a,texture2D(tB,(c+1.)*.5),inside*uP);return;}
      if(uMode<2.5){gl_FragColor=mix(a,texture2D(tB,vUv),uP);return;}
      if(uMode<3.5){float edge=smoothstep(uP-.05,uP+.05,vUv.x);gl_FragColor=mix(texture2D(tB,vUv),a,edge);return;}
      gl_FragColor=mix(a,texture2D(tB,vUv),step(hash(floor(vUv*120.)),uP));
    }`,depthTest:false,depthWrite:false
});
const transScene=new THREE.Scene(),transCam=new THREE.OrthographicCamera(-1,1,1,-1,0,1);
transScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2,2),transMat));

/* ---- homography 4 点求解 ---- */
function solve8(A,b){const n=b.length,M=A.map((r,i)=>[...r,b[i]]);
  for(let col=0;col<n;col++){let piv=col;for(let r=col+1;r<n;r++)if(Math.abs(M[r][col])>Math.abs(M[piv][col]))piv=r;
    [M[col],M[piv]]=[M[piv],M[col]];const d=M[col][col];if(Math.abs(d)<1e-12)continue;
    for(let c=col;c<=n;c++)M[col][c]/=d;
    for(let r=0;r<n;r++){if(r===col)continue;const f=M[r][col];for(let c=col;c<=n;c++)M[r][c]-=f*M[col][c];}}
  return M.map(r=>r[n]);}
function homography(src,dst){const A=[],b=[];
  for(let i=0;i<4;i++){const [x,y]=src[i],[u,v]=dst[i];A.push([x,y,1,0,0,0,-u*x,-u*y]);b.push(u);A.push([0,0,0,x,y,1,-v*x,-v*y]);b.push(v);}
  const h=solve8(A,b);return new THREE.Matrix3().set(h[0],h[1],h[2],h[3],h[4],h[5],h[6],h[7],1);}

/* ---- 场景构建（fx 注册表驱动） ---- */
const scenes=[];
function buildSlide(idx){
  const s=DATA.slides[idx],fx=s.fx||{};
  const scene=new THREE.Scene(),group=new THREE.Group();scene.add(group);
  const atoms=fx.scene||[s.scene||'curve'];
  const updaters=atoms.map(name=>SceneAtoms[name]?SceneAtoms[name](group,accent):null).filter(Boolean);
  const sf=fx.sceneFx||{};
  if(sf.depth)group.position.z-=sf.depth;
  if(sf.offset)group.position.x+=sf.offset[0]||0,group.position.y+=sf.offset[1]||0;
  if(sf.scale&&sf.scale!==1)group.scale.setScalar(sf.scale);
  const light=new THREE.DirectionalLight(0xffffff,2);light.position.set(5,8,6);scene.add(light);
  scene.add(new THREE.AmbientLight(accent,.6));
  const txt=new GlyphText(s.title||'',DATA.theme?.ink||'#ffffff',140);
  txt.mesh.position.set(0,1.6,1.5);txt.mesh.scale.setScalar(Math.min(1,6.5/(txt.totalW/140)));
  const sub=new GlyphText(s.subtitle||'',DATA.theme?.accent||'#5eead4',72);
  sub.mesh.position.set(0,0.5,1.5);sub.mesh.scale.setScalar(Math.min(1,8.5/(sub.totalW/72)));
  const textScene=new THREE.Scene();textScene.add(txt.mesh);textScene.add(sub.mesh);
  const tf=fx.text||{};
  const scrim=fx.scrim||{};
  if(scrim.opacity>0){
    const mat=new THREE.ShaderMaterial({
      uniforms:{uO:{value:scrim.opacity},uSoft:{value:scrim.soft??0.62}},
      vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader:`precision highp float;uniform float uO,uSoft;varying vec2 vUv;
        void main(){vec2 d=(vUv-.5)*2.;float r=length(d);float a=(1.-smoothstep(uSoft,1.,r))*uO;gl_FragColor=vec4(0.,0.,0.,a);}`,
      transparent:true,depthTest:false,depthWrite:false
    });
    const m=new THREE.Mesh(new THREE.PlaneGeometry(scrim.width||16,scrim.height||6),mat);
    m.position.set(0,1.0,1.2);m.renderOrder=-1;textScene.add(m);
  }
  [txt,sub].forEach(t=>{
    const style=Math.max(0,TEXT_STYLES.indexOf(tf.style||'rise'));
    t.mats.forEach(m=>{m.uniforms.uStyle.value=style;m.uniforms.uStagger.value=tf.stagger??.5;
      m.uniforms.uSkew.value=tf.skew||0;m.uniforms.uRot.value=tf.rot||0;m.uniforms.uWave.value=tf.wave||0;});
  });
  return {scene,textScene,group,updaters,txt,sub,fx,post:fx.post||DATA.fx?.post||null,camera:fx.camera||DATA.fx?.camera||null};
}
function ensure(idx){return scenes[idx]||(scenes[idx]=buildSlide(idx));}

/* ---- 全屏 RT 与当前状态 ---- */
function makeRT(){return new THREE.WebGLRenderTarget(2,2,{minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter});}
const rtA=makeRT(),rtB=makeRT(),postRT=makeRT();
let cur=0,trans=null,enterStart=performance.now(),lastT=performance.now();
const dots=el('dots');DATA.slides.forEach(()=>dots.appendChild(document.createElement('i')));
function updateHUD(idx){const s=DATA.slides[idx];
  el('kicker').textContent=`${String(idx+1).padStart(2,'0')} / ${String(DATA.slides.length).padStart(2,'0')}`;
  el('title').textContent=s.title||'';el('sub').textContent=s.subtitle||'';el('note').textContent=s.note||'';
  [...dots.children].forEach((d,i)=>d.classList.toggle('on',i===idx));}
function go(n){const next=(n+DATA.slides.length)%DATA.slides.length;if(next===cur)return;
  ensure(cur);ensure(next);trans={from:cur,to:next,start:performance.now()};cur=next;updateHUD(cur);
  const ttype=(DATA.transition&&DATA.transition.type)||'portal';
  AudioFX.play(ttype==='portal'?'whoosh':'select');}
addEventListener('keydown',e=>{
  if(e.key==='ArrowRight'||e.key===' '){e.preventDefault();go(cur+1);}
  if(e.key==='ArrowLeft')go(cur-1);
  if(e.key.toLowerCase()==='n')document.body.classList.toggle('notes');});
ensure(0);updateHUD(0);

/* ---- 渲染一页到 RT ---- */
function renderSlide(item,target,t,p,dt,textAlpha=1){
  item.updaters.forEach(fn=>fn&&fn(t,dt));
  item.txt.animate(textAlpha<1?1:p,t);item.sub.animate(textAlpha<1?1:p,t);
  [item.txt,item.sub].forEach(x=>x.mats.forEach(m=>{m.uniforms.uAlpha.value=textAlpha;}));
  const base=new THREE.Vector3((p-.5)*2.4,1.0+p*.6,9);
  applyCamera(item.camera,t,base);
  renderer.setRenderTarget(target);
  renderer.autoClear=false;
  renderer.setClearColor(0x000000,0);renderer.clear(true,true,true);
  renderer.render(item.scene,camera);
  renderer.clearDepth();renderer.render(item.textScene,camera);
  renderer.autoClear=true;
}

/* ---- 主循环 ---- */
function frame(){
  requestAnimationFrame(frame);
  const now=performance.now(),t=clock.getElapsedTime(),dt=Math.min(.05,(now-lastT)/1000);lastT=now;
  const W=innerWidth,H=innerHeight;
  const sz=renderer.getSize(new THREE.Vector2());
  if(sz.x!==W||sz.y!==H){renderer.setSize(W,H,false);rtA.setSize(W,H);rtB.setSize(W,H);postRT.setSize(W,H);}
  camera.aspect=W/H;camera.updateProjectionMatrix();
  const enter=clamp((now-enterStart)/700);
  const dst=ensure(cur);
  if(trans){
    const p=clamp((now-trans.start)/((DATA.transition&&DATA.transition.duration)||900)),e=ease(p);
    const src=ensure(trans.from);
    renderSlide(src,rtA,t,1,dt,1-ease(clamp(e*3)));
    renderSlide(dst,rtB,t,e,dt,ease(clamp((e-.6)*3)));
    const ttype=(DATA.transition&&DATA.transition.type)||'portal';
    const mode={portal:1,fade:2,wipe:3,dissolve:4}[ttype]||1;
    if(mode===1){const s=1-.6*e,off=.12*e;
      const quad=[[-s+off,s+off],[s+off,s+off],[s+off,-s+off],[-s+off,-s+off]];
      const full=[[-1,1],[1,1],[1,-1],[-1,-1]];
      transMat.uniforms.uH.value.copy(homography(quad,full));}
    transMat.uniforms.tA.value=rtA.texture;transMat.uniforms.tB.value=rtB.texture;
    transMat.uniforms.uP.value=e;transMat.uniforms.uMode.value=mode;
    renderer.setRenderTarget(postRT);renderer.render(transScene,transCam);
    if(p>=1)trans=null;
  }else{
    renderSlide(dst,rtA,t,enter,dt);
    transMat.uniforms.tA.value=rtA.texture;transMat.uniforms.uMode.value=0;
    renderer.setRenderTarget(postRT);renderer.render(transScene,transCam);
  }
  // 后处理原子：postRT → 屏幕
  const post=dst.post||DATA.fx?.post;
  if(post){PostFX(renderer,postRT,null,post,t);}
  else{
    transMat.uniforms.tA.value=postRT.texture;transMat.uniforms.uMode.value=0;
    renderer.setRenderTarget(null);renderer.render(transScene,transCam);
  }
  renderer.setRenderTarget(null);
}
function curveX(v){return (v-.5)*18;}
function curveY(v){return Math.exp((v-.5)*3)*.6;}
frame();
</script>
</body></html>

'''


def build(outline: dict, offline: bool) -> str:
    data = json.dumps({
        "title": outline.get("title", "3D Deck"),
        "theme": outline.get("theme", {}),
        "slides": outline.get("slides", []),
    }, ensure_ascii=False, separators=(",", ":"))
    if "</script>" in data.lower():
        raise SystemExit("outline 数据包含 </script>，拒绝生成以免破坏 HTML")
    url = "./three.module.js" if offline else THREE_CDN
    html = (TEMPLATE
            .replace("__TITLE__", outline.get("title", "3D Deck"))
            .replace("__BG__", outline.get("theme", {}).get("bg", "#0d1016"))
            .replace("__INK__", outline.get("theme", {}).get("ink", "#e8edf5"))
            .replace("__ACCENT__", outline.get("theme", {}).get("accent", "#5eead4"))
            .replace("__THREE_URL__", url)
            .replace("__DATA__", data))
    return html


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("outline")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--offline", action="store_true", help="引用同目录 three.module.js")
    args = ap.parse_args()
    outline = json.loads(Path(args.outline).read_text(encoding="utf-8"))
    if not isinstance(outline.get("slides"), list) or not outline["slides"]:
        raise SystemExit("outline.slides 必须是非空数组")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(outline, args.offline), encoding="utf-8")
    print(f"built {out} ({out.stat().st_size} bytes, {len(outline['slides'])} slides)")


if __name__ == "__main__":
    main()

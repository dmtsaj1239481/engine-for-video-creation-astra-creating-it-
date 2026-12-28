#version 330
in vec3 P,N,C,L;
uniform sampler2DShadow depthMap;
uniform vec3 eye;
uniform vec3 sun;
uniform int style;
uniform float dist;
layout (location=0) out vec4 color;
layout (location=1) out vec4 geom;
float hash(vec2 p){return fract(sin(dot(p,vec2(92.01,13.14)))*4715.51);}
void main(){
    vec3 n=normalize(N);
    vec3 v=normalize(eye-P);
    if (dot(v,n)<0.) n=-n;
    if(style==6 || style==1){
        vec3 face=normalize(cross(dFdx(P),dFdy(P)));
        n=normalize(mix(n,face,style==6?1.:.64));
    }
    float d=clamp(dot(n,sun),0.,1.);
    float rim=pow(1.-max(dot(v,n),0.),3.);
    float gloss=max(dot(n,normalize(sun+v)),0.);
    float bias=0.00048+0.0012*(1.-d);
    float vis=1.;
    if (d>0. && L.x>0. && L.x<1. && L.y>0. && L.y<1.) {
        vec2 px=0.85/vec2(textureSize(depthMap,0));
        vec3 l=vec3(L.xy,L.z-bias);
        vis=(texture(depthMap,l+vec3(px,0.))+texture(depthMap,l-vec3(px,0.))
            +texture(depthMap,l+vec3(-px.x,px.y,0.))+texture(depthMap,l+vec3(px.x,-px.y,0.)))*.25;
    }
    if(style==1||style==2) d=smoothstep(.17,.23,d)*.57+smoothstep(.66,.7,d)*.3;
    vec3 albedo=C;
    if(style==5) albedo=mix(albedo,vec3(.94,.68,.54),.24);
    if(style==10) albedo=mix(vec3(.56,.66,.73),C,step(C.g+.14,C.r)*.85);
    vec3 ambient=mix(vec3(.50,.39,.43), vec3(.72,.83,.96),n.y*.5+.5);
    vec3 rgb=albedo*(ambient+vec3(.53,.43,.32)*d*vis);
    float spec=pow(gloss,style==5?10.:54.)*vis;
    rgb+=vec3(1.,.92,.78)*spec*(style==11||style==10?.34:.085);
    rgb+=rim*(.03+.17*max(n.y,0.))*vec3(1,.98,.88);
    if(style==4) rgb=vec3(.025,.135,.32)+vec3(.045,.14,.18)*(d*vis+rim);
    if(style==5) rgb+=.045*(hash(floor(P.xy*240.)+floor(P.z*200.))-.5);
    if(style==7) rgb=mix(rgb,vec3(.93,.89,.70),clamp((length(P-eye)/dist-.88)*.50,0.,.32));
    if(style==8) rgb=mix(rgb*vec3(.67,.84,1.08),rgb*vec3(1.11,.98,.88),d*vis)+rim*.12;
    if(style==9) rgb=mix(vec3(.01,.08,.16),vec3(.20,.99,1.),rim*.65+(.12+.34*C.r)*d+.08)+.28*C*step(C.g+.2,C.r);
    if(style==11) rgb=pow(max(rgb,vec3(0.)),vec3(1.16));
    color=vec4(rgb,1.);
    geom=vec4(n,length(eye-P)/dist);
}

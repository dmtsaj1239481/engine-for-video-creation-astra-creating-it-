#version 330
in vec2 uv;
uniform sampler2D s;
uniform float t;
uniform vec3 lights[9];
out vec4 frag;
float hash(vec2 p){vec3 x=fract(p.xyx*vec3(.1031,.1047,.0973));x+=dot(x,x.yxz+33.33);return fract((x.x+x.y)*x.z);}
void main(){
 vec4 c=texture(s,uv);
 vec2 ratio=vec2(.5625,1.);
 vec2 p=uv*ratio;
 vec2 r=(p+vec2(t*.037,0))*9.;
 float a=hash(floor(r));
 vec3 am=vec3(1.,.41,.062);
 vec3 b=vec3(.043,.057,.093)+vec3(.11,.022,.03)*uv.y;
 b+=mix(am,vec3(.12,.43,.52),step(.86,a))*.26*(1.-smoothstep(.11,.27,length(fract(r)-vec2(.22+a*.5,.48))))*step(.64,a);
 b+=.12*am*max(0.,.77-uv.x);
 vec3 col=mix(b,c.rgb,c.a);
 for(int i=0;i<9;i++){
   float k=lights[i].z;
   vec2 x=ratio*(uv-lights[i].xy);
   col+=am*.0028*k*k/(.0027*k*k+.000002+dot(x,x)*2.);
 }
 col*=1.-.6*dot(uv-.5,uv-.5);
 col+=.018*(hash(gl_FragCoord.xy)-.5);
 frag=vec4(col,1.);
}

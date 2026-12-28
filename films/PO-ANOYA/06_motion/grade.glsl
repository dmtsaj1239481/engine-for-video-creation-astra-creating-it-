#version 330
in vec2 uv;
uniform sampler2D s;
uniform float t,ratio;
out vec4 frag;
float hash(vec2 p){vec3 v=fract(p.xyx*vec3(.1031,.1047,.0973));v+=dot(v,v.yxz+33.33);return fract((v.x+v.y)*v.z);}
void main(){
 vec2 px=1./textureSize(s,0);
 vec4 c=texture(s,uv);
 float nearAlpha=0.;
 for(int i=0;i<4;i++){
 vec2 axis=i==0?vec2(1,0):i==1?vec2(-1,0):i==2?vec2(0,1):vec2(0,-1);
 nearAlpha=max(nearAlpha,texture(s,uv+axis*px*1.6).a);
 }
 c.rgb=mix(c.rgb,vec3(.028,.012,.035),.78*max(nearAlpha-c.a,0.));
 vec2 q=uv*vec2(ratio,1.);
 for(int i=0;i<3;i++){
 float z=float(i);
 float depth=1.+z*.74;
 vec2 r=vec2(q.x-.083*q.y,q.y +t*(i==0?.93:i==1?1.46:-.57))*vec2(174.,29.)/depth;
 vec2 o=floor(r);
 float a=hash(o);
 vec2 d=fract(r)-vec2(.2+.6*a,.5);
 float streak=(1.-smoothstep(.01,.23,abs(d.x)))*max(0.,1.-abs(d.y)*2.);
 c.rgb+=vec3(.74,.9,1.)*streak*step(.77,a)*(.36-.21*c.a)*(i==2?.7:1.);
 }
 vec2 v=uv-.5;
 c.rgb*=1.-.67*dot(v,v);
 c.rgb+=.026*(hash(gl_FragCoord.xy)-.5);
 frag=vec4(c.rgb,1);
}

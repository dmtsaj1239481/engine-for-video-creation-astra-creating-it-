#version 330
in vec2 uv;
uniform vec3 eye;
uniform mat3 basis;
uniform float ratio,lens,t;
out vec4 col;
float hash(vec2 p){vec3 x=fract(p.xyx*vec3(.1031,.1047,.0973));x+=dot(x,x.yxz+33.33);return fract((x.x+x.y)*x.z);}
vec3 amber=vec3(1.,.49,.156),cyan=vec3(.13,.54,.92);
float circle(vec2 p,float r){return 1.-smoothstep(r-.004,r+.005,length(p));}
vec3 city(vec2 p){
 vec3 b=vec3(.016,.053,.098)+.16*cyan*max(0.,.74-length(p*vec2(.4,1.)));
 vec2 st=p*vec2(43.,29.);
 vec2 box=floor(st); vec2 f=fract(st);
 float a=hash(box);float h=hash(vec2(box.x,27.));
 if(p.y<.12+.35*h){
 b*=.51;
 vec2 spot=f-.5;
 float lit=smoothstep(.67,.81,a);
 b+=mix(cyan,amber,step(.8,a))*lit*(1.-smoothstep(.09,.53,length(spot)))*.47;
 }
 for(int j=0;j<4;j++){
 float k=float(j);float q=2.6+k;
 vec2 d=p-vec2(-.32+.223*k,.094+.034*sin(q*3.));
 vec3 lc=(j==2||j==0)?amber:cyan;
 b+=lc*.09/(.1+pow(length(d)*8.,2.));
 b+=lc*circle(d,.017)*1.4;
 b*=.52+.48*smoothstep(.003,.014,abs(d.x)+max(d.y+.018,0.));
 b+=vec3(1.1,.09,.038)*circle(d+vec2(.03,.08),.01);
 for(int i=0;i<5;i++){
 vec2 dd=d+vec2(.055-.024*float(i),.152);
 b+=lc*.43*circle(dd,.012);
 }
 }
 b+=amber*.07/(.10+pow(length(p+vec2(.22,.04))*6.,2.));
 return b;
}
void main(){
 vec3 ray=normalize(basis*vec3((uv*2.-1.)*vec2(ratio,1.),lens));
 vec2 p=vec2(atan(ray.x,-ray.z),asin(ray.y));
 vec3 c=city(p);
 if(ray.y<-.001){
 vec3 pt=eye-ray*eye.y/ray.y;
 vec2 a=pt.xz;
 float n=hash(floor(a*vec2(100,180)));
 float wet=hash(floor(a*vec2(18,56)));
 float shade=.18+.12*n+.1*wet;
 float stripe=1.-smoothstep(.19,.21,abs(mod(a.y+.37,.78)-.39));
 stripe*=1.-smoothstep(1.44,1.47,abs(a.x));
 vec2 wobble=vec2((n-.5)*.019,sin(a.y*34.+a.x*8.)*.01+(wet-.5)*.095);
 vec3 ref=city(p*vec2(1.,-.43)+wobble);
 c=vec3(.12,.22,.32)*shade+(.16+.23*n)*stripe*vec3(.56,.71,.78);
 c+=ref*vec3(.85,.9,.91)*(.42+.4*wet);
 vec2 d=fract(a*2.)-.5;
 float age=fract(t*1.68+hash(floor(a*2.)));
 c+=.1*(1.-smoothstep(.0,.017,abs(length(d)-age*.4)))*(1.-age);
 c+=vec3(.37,.012,.03)*(1.-smoothstep(.04,.64,length((a-vec2(0.,.55))*vec2(1.,.51))+.12*n));
 c*=1.-.57*exp(-dot(a,a)*3.3);
 c=mix(c,city(vec2(p.x,0.))*0.6+vec3(.025,.058,.083),smoothstep(4.,21.,length(pt-eye)));
 }
 c=mix(c,city(vec2(p.x,max(p.y,0.))),smoothstep(-.042,0.,p.y));col=vec4(c,0.);
}

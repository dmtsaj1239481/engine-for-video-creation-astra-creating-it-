#version 330
in vec3 W,U,C,N;
uniform vec3 eye;
uniform float time;
uniform int burn;
out vec4 frag;
void main(){
 if(burn==1){frag=vec4(mix(vec3(2.,1.5,.7),vec3(1.5,.27,.01),smoothstep(.025,.12,U.y)),1.);return;}
 vec3 n=normalize(N);vec3 v=normalize(eye-W);vec3 l=normalize(vec3(.074*sin(time*1.7),1.,0.)-W);
 vec3 a=normalize(vec3(-1.,.7,-.5));
 float warm=1.-smoothstep(2.08,2.6,time);
 float d=clamp(dot(n,l)*.62+dot(n,a)*.37+.08,0.,1.);
 vec3 b=C*(vec3(.25,.21,.25)+d*vec3(1.2,.80,.48)*(.58+.28*warm));
 b+=.16*pow(max(0.,dot(n,normalize(v+l))),18.)*vec3(1.,.68,.3);
 b+=vec3(.22,.35,.5)*pow(1.-abs(dot(v,n)),3.)*max(0.,n.x+.36);
 frag=vec4(b,1.);
}

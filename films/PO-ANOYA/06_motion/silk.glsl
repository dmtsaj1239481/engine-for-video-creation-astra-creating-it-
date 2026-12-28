#version 330
in vec3 W,N,U,C;
uniform vec3 eye;
out vec4 frag;
float hash(vec2 p){vec3 x=fract(p.xyx*vec3(.1031,.1047,.0973));x+=dot(x,x.yxz+33.33);return fract((x.x+x.y)*x.z);}
void main(){
 vec3 v=normalize(eye-W);
 vec3 n=normalize(N);
 bool top=dot(v,n)>0.;
 if(!top)n=-n;
 vec3 lamp=normalize(vec3(-.74,.52,-.51));
 vec3 edge=normalize(vec3(.72,.4,-.4));
 float nl=dot(n,lamp), rim=pow(1.-max(0.,dot(n,v)),2.6);
 float key=.24+.18*smoothstep(-.55,.2,nl)+.58*max(nl,0.);
 vec3 col=C*(key*vec3(1.14,.93,.87)+.16*vec3(.55,.85,1.1));
 float gleam=pow(max(dot(n,normalize(lamp+v)),0.),35.);
 col+=vec3(1.,.6,.32)*(gleam*.8+rim*max(nl,0.));
 col+=vec3(.34,.78,1.05)*(.54*pow(max(dot(n,normalize(edge+v)),0.),48.)+.62*rim*max(0.,dot(n,edge)));
 if(C.r>.71&&C.g<.14){
   vec2 st=U.xz*108.;
   vec2 grid=floor(st);
   vec2 p=fract(st)-.5;
   float a=hash(grid);
   vec2 d=(p+.18*vec2(sin(20.*a),cos(7.*a)))*vec2(1.,1.37);
   float bead=(1.-smoothstep(.095,.18,length(d)))*step(.76,a);
   col+=C*.23*max(0.,1.-abs(U.y-.22)*5.);
   col*=.985+.025*hash(floor(U.xz*1320.));
   col=mix(col,col*.6+vec3(1.,.78,.55)*smoothstep(.07,.12,d.x+d.y)*1.75,bead);
 }
 frag=vec4(col,1.);
}

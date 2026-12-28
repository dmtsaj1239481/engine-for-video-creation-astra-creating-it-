#version 330
in vec2 uv;
uniform sampler2D imageTex;
uniform sampler2D geomTex;
uniform vec3 sky, horizon;
uniform int style;
out vec4 frag;
void main(){
    vec2 res=textureSize(imageTex,0), px=1./res;
    vec4 g=texture(geomTex,uv);
    vec3 c=texture(imageTex,uv).rgb;
    float edge=0., occ=0.;
    bool outline=style==1 || style==2 || style==4 || style==9 || style==10;
    if(g.a==0.){
        c=mix(horizon,sky,smoothstep(.08,1.05,uv.y+.12*uv.x));
        if(style==4 || style==10){
            vec2 grid=abs(fract(gl_FragCoord.xy/(min(res.x,res.y)/12.))-.5);
            c+=vec3(.28,.78,1.)*.15*step(min(grid.x,grid.y),.017);
        }
    } else {
        float linewidth=clamp(min(res.x,res.y)/480.,1.,4.)*(style==2?1.5:1.);
        for(int i=0;i<4;i++){
            vec2 u=(i==0?vec2(1,0):(i==1?vec2(-1,0):(i==2?vec2(0,1):vec2(0,-1))));
            vec4 far=texture(geomTex,uv+px*u*linewidth*3.).rgba;
            float diff=g.w-far.w;
            occ+=smoothstep(.002,.035,diff)*(1.-smoothstep(.04,.14,diff));
            if(outline){
                vec4 h=texture(geomTex,uv+px*u*linewidth);
                edge=max(edge,max(smoothstep(.010,.032,abs(h.w-g.w)),smoothstep(.24,.76,1.-dot(h.xyz,g.xyz))));
            }
        }
        c*=1.-occ*.10;
        if(outline){
            vec3 ink=style==4||style==9?vec3(.68,.96,1.):vec3(.067,.087,.137);
            c=mix(c,ink,edge*(style==1?.44:.94));
        }
    }
    vec2 q=uv-.5;
    c*=1.-(style==8?.53:.16)*dot(q,q);
    frag=vec4(c,1.);
}

#version 330
in vec3 pos;
in vec3 normal;
in mat4 model;
in vec3 tint;
uniform mat4 viewproj;
uniform mat4 light;
out vec3 P,N,C,L;
void main(){
    vec4 p=model * vec4(pos,1.);
    P=p.xyz; C=tint;
    N=normalize(transpose(inverse(mat3(model))) * normal);
    L=(light*p).xyz*.5+.5;
    gl_Position=viewproj*p;
}

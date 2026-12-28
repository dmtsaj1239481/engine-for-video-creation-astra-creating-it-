#version 330
in vec3 position,normal,dye;
uniform mat4 vp,model;
out vec3 W,N,U,C;
void main(){
 W=(model*vec4(position,1)).xyz; N=mat3(model)*normal;U=position;C=dye;
 gl_Position=vp*vec4(W,1);
}

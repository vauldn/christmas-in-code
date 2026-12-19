// Small subpixel type renderer. The floating-point canvas stores additive RGB light.
#include <cmath>
#include <algorithm>
#ifdef _WIN32
#define OUT extern "C" __declspec(dllexport)
#else
#define OUT extern "C"
#endif
OUT void glyphs(float* frame,int w,int h,const float* pos,const float* rgb,const int* ids,
                const float* letters,int stride,int n, int size) {
    for(int k=0;k<n;k++){
        const float* col=rgb+3*k;
        if(col[0]+col[1]+col[2]<1.f)continue;
        float xx=pos[2*k], yy=pos[2*k+1];
        int x=(int)xx, y=(int)yy;
        if(x<size/2||y<size/2||x>=w-size/2-1||y>=h-size/2-1)continue;
        float u=xx-x, v=yy-y;
        const float* a=letters+ids[k]*stride;
        for(int i=0;i<size;i++){
            float *p=frame+3*((y-size/2+i)*w+x-size/2);
            for(int j=0;j<size;j++,a++,p+=3){
                if(*a==0)continue;
                for(int c=0;c<3;c++){
                    float s=col[c]*(*a),L=s*(1-u),R=s*u;
                    p[c]+=L*(1-v); p[c+3]+=R*(1-v);
                    p[c+w*3]+=L*v;p[c+w*3+3]+=R*v;
                }
            }
        }
    }
}
OUT void finish(const float* img, const float* glow, unsigned char* dst, int n) {
    for(int k=0;k<n;k++){
        float r=img[k]+glow[k];
        if(r>180)r=255.f-5625.f/(r-105.f);
        dst[k]=(unsigned char)std::max(0.f,r+.5f);
    }
}

// The Living Cell simulation engine in C: hard spheres of many sizes, fixed filaments, periodic box.
// Same rule as engine.py: a Gaussian move of variance 2 D0 dt per axis, refused if it overlaps.
// Usage: bd input.txt seed dt_us t_equil_us t_total_us t_frame_us lagmin lagmax traj_or_-   (nm, microseconds)
// input: L n_mobile n_static ; mobile rows: radius D0 class ; static rows: x y z radius
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <stdint.h>
#include <string.h>
static uint64_t s[4];
static inline uint64_t rotl(uint64_t x,int k){return (x<<k)|(x>>(64-k));}
static inline uint64_t nx(void){uint64_t r=rotl(s[1]*5,7)*9,t=s[1]<<17;s[2]^=s[0];s[3]^=s[1];s[1]^=s[2];s[0]^=s[3];s[2]^=t;s[3]=rotl(s[3],45);return r;}
static inline double U(void){return (nx()>>11)*0x1.0p-53;}
static double sp;static int has=0;
static inline double G(void){if(has){has=0;return sp;}double u,v,q;do{u=2*U()-1;v=2*U()-1;q=u*u+v*v;}while(q>=1||q==0);q=sqrt(-2*log(q)/q);sp=v*q;has=1;return u*q;}
static int N,M,T,nc,nb;static double L,*X,*R,*D,rs,w;static int *cls,*head,*nxt,*big;
static inline int ci(double x){int c=(int)(x/w);return c>=nc?nc-1:c<0?0:c;}
static inline int cell(const double*p){return (ci(p[0])*nc+ci(p[1]))*nc+ci(p[2]);}
static inline double d2(const double*a,const double*b){double q=0;for(int k=0;k<3;k++){double d=a[k]-b[k];if(d>L/2)d-=L;else if(d<-L/2)d+=L;q+=d*d;}return q;}
static int hit(int i,const double*p,int upto){ // spheres above radius rs are in the list 'big', the others in cells of width w
  double r=R[i];for(int b=0;b<nb;b++){int j=big[b];if(j!=i&&(j<upto||j>=N)){double q=r+R[j];if(d2(p,X+3*j)<q*q)return 1;}}
  int m=(int)ceil((r+rs)/w);int a=ci(p[0]),b=ci(p[1]),c=ci(p[2]);if(2*m+1>nc){for(int j=0;j<T;j++)if(j!=i&&R[j]<=rs&&(j<upto||j>=N)){double q=r+R[j];if(d2(p,X+3*j)<q*q)return 1;}return 0;}
  for(int x=-m;x<=m;x++){int A=(a+x+nc)%nc;for(int y=-m;y<=m;y++){int B=(b+y+nc)%nc;for(int z=-m;z<=m;z++){int C=(c+z+nc)%nc;for(int j=head[(A*nc+B)*nc+C];j>=0;j=nxt[j])if(j!=i){double q=r+R[j];if(d2(p,X+3*j)<q*q)return 1;}}}}
  return 0;}
static int cmp(const void*a,const void*b){double u=*(const double*)a,v=*(const double*)b;return u<v?-1:u>v;}
static void put(int i){if(R[i]>rs)return;int c=cell(X+3*i);nxt[i]=head[c];head[c]=i;}
int main(int ac,char**av){
  FILE*f=fopen(av[1],"r");uint64_t z=strtoull(av[2],0,10)*0x9E3779B97F4A7C15ull+7;for(int i=0;i<4;i++){z+=0x9E3779B97F4A7C15ull;uint64_t y=z;y=(y^(y>>30))*0xBF58476D1CE4E5B9ull;y=(y^(y>>27))*0x94D049BB133111EBull;s[i]=y^(y>>31);}
  double dt=atof(av[3]),te=atof(av[4]),tt=atof(av[5]),tf=atof(av[6]);int l0=atoi(av[7]),l1=atoi(av[8]);
  if(fscanf(f,"%lf %d %d",&L,&N,&M)!=3)return 1;T=N+M;X=calloc(3*T,8);R=malloc(8*T);D=malloc(8*N);cls=malloc(4*N);nxt=malloc(4*T);big=malloc(4*T);
  for(int i=0;i<N;i++)if(fscanf(f,"%lf %lf %d",R+i,D+i,cls+i)!=3)return 1;for(int i=N;i<T;i++)if(fscanf(f,"%lf %lf %lf %lf",X+3*i,X+3*i+1,X+3*i+2,R+i)!=4)return 1;fclose(f);
  double*so=malloc(8*N);memcpy(so,R,8*N);qsort(so,N,8,cmp);rs=so[N>60?N-61:N-1];if(so[N-1]<=1.3*rs)rs=so[N-1];nb=0;for(int i=0;i<T;i++)if(R[i]>rs)big[nb++]=i;nc=(int)(L/(2*rs));if(nc<3)nc=3;if(nc>200)nc=200;w=L/nc;head=malloc(4*(size_t)nc*nc*nc);memset(head,-1,4*(size_t)nc*nc*nc);
  for(int i=N;i<T;i++)put(i);
  for(int i=0;i<N;i++){int ok=0;for(long q=0;q<4000000;q++){for(int k=0;k<3;k++)X[3*i+k]=U()*L;if(!hit(i,X+3*i,i)){ok=1;break;}}if(!ok){fprintf(stderr,"placed %d of %d\n",i,N);return 2;}put(i);}
  double*sd=malloc(8*N),*x=calloc(3*N,8),*y=calloc(3*N,8);for(int i=0;i<N;i++)sd[i]=sqrt(2*D[i]*dt);
  int per=(int)lround(tf/dt);if(per<1)per=1;int nf=(int)lround(tt/(per*dt)),ne=(int)lround(te/(per*dt));float*F=malloc((size_t)(nf+1)*N*6*4);long*acc=calloc(N,8),*tr=calloc(N,8);
  for(int fr=-ne;fr<=nf;fr++){
    if(fr==0){memset(x,0,24*(size_t)N);memset(y,0,24*(size_t)N);memset(acc,0,8*(size_t)N);memset(tr,0,8*(size_t)N);}
    if(fr>=0)for(int i=0;i<N;i++)for(int k=0;k<3;k++){F[((size_t)fr*N+i)*6+k]=x[3*i+k];F[((size_t)fr*N+i)*6+3+k]=y[3*i+k];}
    if(fr==nf)break;
    for(long q=(long)per*N;q>0;q--){int i=nx()%N;double p[3],d[3];for(int k=0;k<3;k++){d[k]=G()*sd[i];y[3*i+k]+=d[k];p[k]=X[3*i+k]+d[k];if(p[k]>=L)p[k]-=L;else if(p[k]<0)p[k]+=L;}tr[i]++;
      if(hit(i,p,T))continue;acc[i]++;if(R[i]<=rs){int a=cell(X+3*i),b=cell(p);if(a!=b){if(head[a]==i)head[a]=nxt[i];else{int j=head[a];while(nxt[j]!=i)j=nxt[j];nxt[j]=nxt[i];}nxt[i]=head[b];head[b]=i;}}for(int k=0;k<3;k++){X[3*i+k]=p[k];x[3*i+k]+=d[k];}}}
  long bad=0;for(int i=0;i<N;i++)if(hit(i,X+3*i,T))bad++;
  printf("# overlaps %ld L %g frames %d dt %g frame_us %g\n",bad,L,nf,dt,per*dt);
  if(strcmp(av[9],"-")){FILE*o=fopen(av[9],"wb");int h[2]={nf+1,N};fwrite(h,4,2,o);fwrite(X,8,3*(size_t)N,o);for(int fr=0;fr<=nf;fr++)for(int i=0;i<N;i++)fwrite(F+((size_t)fr*N+i)*6,4,3,o);fclose(o);}
  // per particle: slope of squared distance against time over lags l0..l1 (least squares), real and free walk
  int nl=9;double lg[9],mt=0;for(int a=0;a<nl;a++){lg[a]=l0+(l1-l0)*a/8;mt+=lg[a]/nl;}
  for(int i=0;i<N;i++){double A=0,B=0;for(int a=0;a<nl;a++){int l=(int)lg[a];double p=0,q=0;for(int t=0;t+l<=nf;t++)for(int k=0;k<3;k++){double u=F[((size_t)(t+l)*N+i)*6+k]-F[((size_t)t*N+i)*6+k],v=F[((size_t)(t+l)*N+i)*6+3+k]-F[((size_t)t*N+i)*6+3+k];p+=u*u;q+=v*v;}double c=(l-mt)/(nf-l+1);A+=c*p;B+=c*q;}
    printf("%d %.4f %.4f %.6g %.6g %.4f\n",cls[i],R[i],D[i],A,B,(double)acc[i]/tr[i]);}
  return 0;}

#include <stdint.h>
#include <stddef.h>

#define LIMINE_REQUESTS __attribute__((used, section(".limine_requests")))
#define LIMINE_REQUESTS_START __attribute__((used, section(".limine_requests_start")))
#define LIMINE_REQUESTS_END __attribute__((used, section(".limine_requests_end")))

struct limine_framebuffer;
struct limine_framebuffer_response { uint64_t revision, framebuffer_count; struct limine_framebuffer **framebuffers; };
struct limine_framebuffer {
    void *address; uint64_t width, height, pitch; uint16_t bpp; uint8_t memory_model;
    uint8_t red_mask_size, red_mask_shift, green_mask_size, green_mask_shift, blue_mask_size, blue_mask_shift;
    uint8_t unused[7]; uint64_t edid_size; void *edid; uint64_t mode_count; void *modes;
};
struct limine_framebuffer_request { uint64_t id[4]; uint64_t revision; struct limine_framebuffer_response *response; };

LIMINE_REQUESTS_START
static volatile uint64_t requests_start[2] = {0xf6b8f4b39de7d1ae, 0xfab91a6940fcb9cf};
LIMINE_REQUESTS
static volatile uint64_t base_revision[3] = {0xf9562b2d5c95a6c8, 0x6a7b384944536bdc, 3};
LIMINE_REQUESTS_END
static volatile uint64_t requests_end[2] __attribute__((used, section(".limine_requests_end"))) = {0xadc0e0531bb10d03, 0x9572709f31764c62};
LIMINE_REQUESTS
static volatile struct limine_framebuffer_request framebuffer_request = {
    .id = {0xc7b1dd30df4c8b88, 0x0a82e883a194f07b, 0x9d5827dcd881dd75, 0xa3148604f6fab11b},
    .revision = 0, .response = NULL
};
static struct limine_framebuffer *fb;

static uint32_t rgb(uint8_t r, uint8_t g, uint8_t b) {
    return ((uint32_t)r << fb->red_mask_shift) | ((uint32_t)g << fb->green_mask_shift) | ((uint32_t)b << fb->blue_mask_shift);
}
static void pixel(int x, int y, uint32_t c) {
    if (x < 0 || y < 0 || (uint64_t)x >= fb->width || (uint64_t)y >= fb->height) return;
    volatile uint32_t *p = (volatile uint32_t *)((uintptr_t)fb->address + (uint64_t)y * fb->pitch + (uint64_t)x * 4);
    *p = c;
}
static void rect(int x, int y, int w, int h, uint32_t c) {
    for (int yy=y; yy<y+h; yy++) for (int xx=x; xx<x+w; xx++) pixel(xx, yy, c);
}
static const uint8_t font[26][7] = {
{14,17,17,31,17,17,17},{30,17,17,30,17,17,30},{14,17,16,16,16,17,14},{30,17,17,17,17,17,30},{31,16,16,30,16,16,31},{31,16,16,30,16,16,16},{14,17,16,23,17,17,15},{17,17,17,31,17,17,17},{14,4,4,4,4,4,14},{7,2,2,2,18,18,12},{17,18,20,24,20,18,17},{16,16,16,16,16,16,31},{17,27,21,21,17,17,17},{17,25,21,19,17,17,17},{14,17,17,17,17,17,14},{30,17,17,30,16,16,16},{14,17,17,17,21,18,13},{30,17,17,30,20,18,17},{15,16,16,14,1,1,30},{31,4,4,4,4,4,4},{17,17,17,17,17,17,14},{17,17,17,17,17,10,4},{17,17,17,21,21,21,10},{17,17,10,4,10,17,17},{17,17,10,4,4,4,4},{31,1,2,4,8,16,31}
};
static int glyph(char c) { for (int i=0;i<26;i++) if ("ABCDEFGHIJKLMNOPQRSTUVWXYZ"[i]==c) return i; return -1; }
static void text(int x,int y,const char *s,uint32_t c,int z) {
    while (*s) { int g=glyph(*s++); if(g>=0) for(int r=0;r<7;r++) for(int k=0;k<5;k++) if(font[g][r]&(1u<<(4-k))) rect(x+k*z,y+r*z,z,z,c); x+=6*z; }
}
static void desktop(void) {
    int w=(int)fb->width,h=(int)fb->height;
    for(int y=0;y<h;y++){ uint8_t t=(uint8_t)(y*55/(h?h:1)); rect(0,y,w,1,rgb(13+t/3,20+t/2,48+t)); }
    rect(0,0,w,30,rgb(17,22,38));
    text(18,10,"INFINITY",rgb(235,241,255),1);
    text(112,10,"DESKTOP",rgb(180,195,220),1);
    int ww=w*2/3,wh=h*2/5; if(ww>650)ww=650; if(wh>300)wh=300;
    int wx=(w-ww)/2,wy=(h-wh)/2-15;
    rect(wx+5,wy+8,ww,wh,rgb(7,10,25)); rect(wx,wy,ww,wh,rgb(31,39,62)); rect(wx,wy,ww,32,rgb(43,53,79));
    rect(wx+14,wy+12,9,9,rgb(255,100,110)); rect(wx+32,wy+12,9,9,rgb(255,190,80)); rect(wx+50,wy+12,9,9,rgb(90,210,145));
    text(wx+28,wy+65,"WELCOME TO",rgb(178,195,230),2);
    text(wx+28,wy+95,"INFINITYOS",rgb(245,248,255),4);
    text(wx+30,wy+155,"YOUR COMPUTER YOUR POSSIBILITIES",rgb(160,181,220),1);
    rect(wx+30,wy+195,150,3,rgb(100,130,255));
    text(wx+30,wy+218,"ALPHA ZERO TWO",rgb(135,160,205),1);
    int dockw=330,dockh=58,dx=(w-dockw)/2,dy=h-dockh-18;
    rect(dx+4,dy+5,dockw,dockh,rgb(8,12,27)); rect(dx,dy,dockw,dockh,rgb(52,62,88));
    const uint32_t colors[5]={0x4f80e8,0x45b98a,0xd18be8,0xe5a34d,0x6aaee8};
    for(int i=0;i<5;i++){ uint32_t c=rgb((colors[i]>>16)&255,(colors[i]>>8)&255,colors[i]&255); rect(dx+17+i*62,dy+12,38,34,c); rect(dx+22+i*62,dy+17,28,24,rgb(230,238,255)); rect(dx+27+i*62,dy+22,18,14,c); }
}
void kmain(void) {
    if(!framebuffer_request.response || framebuffer_request.response->framebuffer_count<1) for(;;)__asm__ volatile("hlt");
    fb=framebuffer_request.response->framebuffers[0];
    if(!fb || fb->bpp!=32 || fb->memory_model!=1) for(;;)__asm__ volatile("hlt");
    desktop();
    for(;;)__asm__ volatile("hlt");
}

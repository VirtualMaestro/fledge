// vkrun SPV ENTRY GX KIND:FILE... : runs a compute entry, KIND s storage or u uniform, writes every file back
#include <vulkan/vulkan.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define C(x) do{VkResult r_=(x);if(r_){fprintf(stderr,"%s: %d\n",#x,r_);exit(3);}}while(0)
static void*rd(const char*p,size_t*n){FILE*f=fopen(p,"rb");if(!f){perror(p);exit(2);}fseek(f,0,SEEK_END);*n=ftell(f);rewind(f);void*b=malloc(*n+4);if(fread(b,1,*n,f)!=*n)exit(2);fclose(f);return b;}
int main(int c,char**v){
 int nb=c-4; size_t n; void*code=rd(v[1],&n);
 VkApplicationInfo ai={VK_STRUCTURE_TYPE_APPLICATION_INFO,.apiVersion=VK_API_VERSION_1_3};
 VkInstanceCreateInfo ii={VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&ai};VkInstance in;C(vkCreateInstance(&ii,0,&in));
 uint32_t k=1;VkPhysicalDevice pd;VkResult r=vkEnumeratePhysicalDevices(in,&k,&pd);if(r<0||!k){fprintf(stderr,"no device\n");return 3;}
 float pr=1;VkDeviceQueueCreateInfo qi={VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueCount=1,.pQueuePriorities=&pr};
 VkPhysicalDeviceFeatures2 ft={VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2};VkPhysicalDeviceVulkan11Features f1={VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_1_FEATURES};VkPhysicalDeviceVulkan12Features f2={VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES};
 ft.pNext=&f1;f1.pNext=&f2;vkGetPhysicalDeviceFeatures2(pd,&ft);
 VkDeviceCreateInfo di={VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.pNext=&ft,.queueCreateInfoCount=1,.pQueueCreateInfos=&qi};VkDevice d;C(vkCreateDevice(pd,&di,0,&d));VkQueue q;vkGetDeviceQueue(d,0,0,&q);
 VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(pd,&mp);uint32_t mt=0;for(;mt<mp.memoryTypeCount;mt++)if((mp.memoryTypes[mt].propertyFlags&6)==6)break;
 VkDescriptorSetLayoutBinding lb[16]={0};VkBuffer b[16];void*map[16];size_t sz[16];VkDescriptorBufferInfo bi[16];VkWriteDescriptorSet w[16];
 for(int i=0;i<nb;i++){char*p=v[4+i];int u=p[0]=='u';void*x=rd(p+2,&sz[i]);
  lb[i]=(VkDescriptorSetLayoutBinding){i,u?VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER:VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1,VK_SHADER_STAGE_COMPUTE_BIT};
  VkBufferCreateInfo ci={VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=sz[i],.usage=u?VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT:VK_BUFFER_USAGE_STORAGE_BUFFER_BIT};C(vkCreateBuffer(d,&ci,0,&b[i]));
  VkMemoryRequirements mr;vkGetBufferMemoryRequirements(d,b[i],&mr);VkMemoryAllocateInfo ma={VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.allocationSize=mr.size,.memoryTypeIndex=mt};VkDeviceMemory m;C(vkAllocateMemory(d,&ma,0,&m));C(vkBindBufferMemory(d,b[i],m,0));C(vkMapMemory(d,m,0,VK_WHOLE_SIZE,0,&map[i]));memcpy(map[i],x,sz[i]);
  bi[i]=(VkDescriptorBufferInfo){b[i],0,VK_WHOLE_SIZE};}
 VkDescriptorSetLayoutCreateInfo lc={VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=nb,.pBindings=lb};VkDescriptorSetLayout sl;C(vkCreateDescriptorSetLayout(d,&lc,0,&sl));
 VkPipelineLayoutCreateInfo pl={VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&sl};VkPipelineLayout pll;C(vkCreatePipelineLayout(d,&pl,0,&pll));
 VkShaderModuleCreateInfo sm={VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=n,.pCode=code};VkShaderModule md;C(vkCreateShaderModule(d,&sm,0,&md));
 VkComputePipelineCreateInfo cp={VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO,.stage={VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_COMPUTE_BIT,.module=md,.pName=v[2]},.layout=pll};VkPipeline p;C(vkCreateComputePipelines(d,0,1,&cp,0,&p));
 VkDescriptorPoolSize ps[2]={{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,16},{VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,16}};VkDescriptorPoolCreateInfo pc={VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=1,.poolSizeCount=2,.pPoolSizes=ps};VkDescriptorPool dp;C(vkCreateDescriptorPool(d,&pc,0,&dp));
 VkDescriptorSetAllocateInfo da={VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=dp,.descriptorSetCount=1,.pSetLayouts=&sl};VkDescriptorSet ds;C(vkAllocateDescriptorSets(d,&da,&ds));
 for(int i=0;i<nb;i++)w[i]=(VkWriteDescriptorSet){VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=ds,.dstBinding=i,.descriptorCount=1,.descriptorType=lb[i].descriptorType,.pBufferInfo=&bi[i]};
 vkUpdateDescriptorSets(d,nb,w,0,0);
 VkCommandPoolCreateInfo cpi={VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};VkCommandPool cpo;C(vkCreateCommandPool(d,&cpi,0,&cpo));VkCommandBufferAllocateInfo ca={VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=cpo,.commandBufferCount=1};VkCommandBuffer cb;C(vkAllocateCommandBuffers(d,&ca,&cb));
 VkCommandBufferBeginInfo bb={VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};C(vkBeginCommandBuffer(cb,&bb));vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,p);vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pll,0,1,&ds,0,0);vkCmdDispatch(cb,atoi(v[3]),1,1);C(vkEndCommandBuffer(cb));
 VkSubmitInfo si={VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cb};C(vkQueueSubmit(q,1,&si,0));C(vkQueueWaitIdle(q));
 for(int i=0;i<nb;i++){FILE*f=fopen(v[4+i]+2,"wb");fwrite(map[i],1,sz[i],f);fclose(f);}
 return 0;}

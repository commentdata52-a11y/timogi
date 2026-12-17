from channels.generic.websocket import AsyncJsonWebsocketConsumer
from channels.db import database_sync_to_async
from .models import Post
class PostConsumer(AsyncJsonWebsocketConsumer):
 async def connect(self):
  self.group='post_'+str(self.scope['url_route']['kwargs']['pk'])
  if not await database_sync_to_async(Post.objects.filter(pk=self.scope['url_route']['kwargs']['pk'],channel__approved=True).exists)(): return await self.close()
  await self.channel_layer.group_add(self.group,self.channel_name); await self.accept()
 async def disconnect(self,code):
  if hasattr(self,'group'): await self.channel_layer.group_discard(self.group,self.channel_name)
 async def reaction_update(self,event): await self.send_json({'updated':True})

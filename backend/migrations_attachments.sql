-- Migration: Add attachments support to chat_messages table
-- This migration adds a JSONB column to store file attachment metadata for each message

-- Add attachments column to chat_messages table
alter table if exists chat_messages
add column if not exists attachments jsonb default '[]'::jsonb;

-- Create index on attachments for faster queries
create index if not exists idx_chat_messages_has_attachments 
on chat_messages using gin(attachments) 
where attachments != '[]'::jsonb;

-- Add comment to document the attachments column structure
comment on column chat_messages.attachments is 
'Array of attachment objects: [{file_id: str, file_name: str, file_type: str, file_url: str, file_size: int}]';

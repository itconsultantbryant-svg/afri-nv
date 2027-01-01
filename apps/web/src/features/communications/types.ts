export type CommChannel = {
  id: string;
  organization_id: string;
  name: string;
  kind: "announcement" | "general" | "department";
  description: string;
  department: string;
  unread_count: number;
  last_message: {
    body: string;
    sender_name: string;
    created_at: string | null;
  } | null;
  created_at: string;
  updated_at: string;
};

export type CommMessage = {
  id: string;
  organization_id: string;
  channel_id: string | null;
  sender_id: string;
  sender_name: string;
  sender_email: string;
  recipient_id: string | null;
  recipient_name: string | null;
  body: string;
  attachments: unknown[];
  created_at: string;
  updated_at: string;
};

export type CommContact = {
  user_id: string;
  name: string;
  email: string;
  role: string;
  unread_count: number;
  last_message_at: string | null;
  last_message: string;
};

export type CommThread =
  { type: "channel"; channel: CommChannel } | { type: "direct"; contact: CommContact };

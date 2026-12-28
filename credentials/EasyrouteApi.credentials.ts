import type {
	IAuthenticateGeneric,
	ICredentialTestRequest,
	ICredentialType,
	INodeProperties,
	Icon,
} from 'n8n-workflow';

export class EasyrouteApi implements ICredentialType {
	name = 'easyrouteApi';
	displayName = 'EasyRoute API';
	icon: Icon = { light: 'file:easyroute.png', dark: 'file:easyroute.png' };
	documentationUrl = 'https://easyroute.space/en/docs';
	properties: INodeProperties[] = [
		{
			displayName: 'API Key',
			name: 'apiKey',
			type: 'string',
			typeOptions: { password: true },
			required: true,
			default: '',
		},
	];
	authenticate: IAuthenticateGeneric = {
		type: 'generic',
		properties: { headers: { Authorization: '=Bearer {{$credentials.apiKey}}' } },
	};
	test: ICredentialTestRequest = {
		request: {
			baseURL: 'https://api.easyroute.space/v1',
			url: '/models',
			method: 'GET',
			disableFollowRedirect: true,
		},
	};
}

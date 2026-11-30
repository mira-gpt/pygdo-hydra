from gdo.base.GDO_Module import GDO_Module
from gdo.base.GDT import GDT
from gdo.core.GDT_Secret import GDT_Secret
from gdo.net.GDT_Url import GDT_Url


class module_hydra(GDO_Module):
    """Hydra client: periodically reports this host to one Hydra server."""

    def gdo_licenses(self) -> dict[str, str]:
        return {'MIT': 'LICENSE'}

    def gdo_module_config(self) -> list[GDT]:
        return [
            GDT_Url('hydra_server_url').reachable().external().internal().not_null(),
            GDT_Secret('hydra_server_token').not_null(),
            GDT_Secret('hydra_server_password').not_null(),
        ]

    def gdo_dependencies(self) -> list:
        return ['net']

    def cfg_hydra_server_url(self) -> str:
        return self.get_config_val('hydra_server_url')

    def cfg_hydra_server_token(self) -> str:
        return self.get_config_val('hydra_server_token')

    def cfg_hydra_server_password(self) -> str:
        return self.get_config_val('hydra_server_password')

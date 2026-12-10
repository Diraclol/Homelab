library ieee;
use ieee.std_logic_1164.all;
entity tb_counter4 is end entity;
architecture sim of tb_counter4 is
  signal clk, rst, en : std_logic := '0';
  signal q : std_logic_vector(3 downto 0);
  signal done : boolean := false;
  type tv is array (natural range <>) of std_logic_vector(3 downto 0);
begin
  dut: entity work.counter4 port map (clk => clk, rst => rst, en => en, q => q);
  clk <= not clk after 5 ns when not done else '0';
  process
    variable errs : integer := 0;
    procedure tick is begin wait until rising_edge(clk); wait for 1 ns; end procedure;
    procedure chk(e : std_logic_vector(3 downto 0); m : string) is
    begin if q /= e then errs := errs + 1; report "MISMATCH " & m severity error; end if; end procedure;
  begin
    rst <= '1'; en <= '1'; tick; chk("0000", "reset");
    rst <= '0';
    tick; chk("0001", "c1"); tick; chk("0010", "c2");
    en <= '0'; tick; chk("0010", "hold");
    en <= '1';
    for i in 3 to 15 loop tick; end loop; chk("1111", "c15");
    tick; chk("0000", "wrap");
    report "TB_DONE ERRORS=" & integer'image(errs) severity note;
    done <= true; wait;
  end process;
end architecture;
